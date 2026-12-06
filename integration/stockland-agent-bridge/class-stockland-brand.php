<?php
/**
 * Company identity (name, short name, tagline, logo) editable from ERP Settings.
 *
 * @package Stockland_ERP
 */

defined( 'ABSPATH' ) || exit;

/**
 * Resolves the organisation identity used across the ERP shell, login, PWA manifest and exports.
 *
 * Defaults describe the reference installation; every value is replaceable from Settings so the
 * same ERP package can be issued to any company without code changes.
 */
class Stockland_Brand {
	const DEFAULT_NAME    = 'Stockland Ethiopia';
	const DEFAULT_SHORT   = 'Stockland';
	const DEFAULT_TAGLINE = 'Global Brands. Local Access.';
	const MAX_LOGO_BYTES  = 2097152;

	/**
	 * Company display name.
	 *
	 * @return string
	 */
	public static function name() {
		$v = trim( (string) Stockland_DB::get_setting( 'business_name', self::DEFAULT_NAME ) );
		return '' === $v ? self::DEFAULT_NAME : $v;
	}

	/**
	 * Short name for tight spaces (PWA home screen, sidebar).
	 *
	 * @return string
	 */
	public static function short_name() {
		$v = trim( (string) Stockland_DB::get_setting( 'brand_short_name', '' ) );
		if ( '' !== $v ) {
			return $v;
		}
		$n = self::name();
		$len = function_exists( 'mb_strlen' ) ? mb_strlen( $n ) : strlen( $n );
		if ( $len <= 16 ) {
			return $n;
		}
		// Shorten on a word boundary ("Stockland Ethiopia" becomes "Stockland"), never mid-word.
		$short = '';
		foreach ( preg_split( '/\s+/', $n ) as $word ) {
			$next = '' === $short ? $word : $short . ' ' . $word;
			$nlen = function_exists( 'mb_strlen' ) ? mb_strlen( $next ) : strlen( $next );
			if ( $nlen > 16 ) {
				break;
			}
			$short = $next;
		}
		if ( '' === $short ) {
			$short = function_exists( 'mb_substr' ) ? mb_substr( $n, 0, 16 ) : substr( $n, 0, 16 );
		}
		return $short;
	}

	/**
	 * Tagline shown under the name.
	 *
	 * @return string
	 */
	public static function tagline() {
		return trim( (string) Stockland_DB::get_setting( 'tagline', self::DEFAULT_TAGLINE ) );
	}

	/**
	 * Product label, e.g. "Acme ERP".
	 *
	 * @return string
	 */
	public static function product_name() {
		return self::name() . ' ERP';
	}

	/**
	 * Attachment id of the uploaded logo, or 0 when the bundled default is used.
	 *
	 * @return int
	 */
	public static function logo_id() {
		$id = (int) Stockland_DB::get_setting( 'brand_logo_id', '0' );
		if ( $id <= 0 || 'attachment' !== get_post_type( $id ) ) {
			return 0;
		}
		$mime = (string) get_post_mime_type( $id );
		return in_array( $mime, array( 'image/jpeg', 'image/png', 'image/webp' ), true ) ? $id : 0;
	}

	/**
	 * Logo URL: the uploaded logo, otherwise the bundled default.
	 *
	 * @return string
	 */
	public static function logo_url() {
		$id = self::logo_id();
		if ( $id ) {
			$url = wp_get_attachment_url( $id );
			if ( $url ) {
				return esc_url_raw( $url );
			}
		}
		return esc_url_raw( STOCKLAND_PLUGIN_URL . 'assets/stockland-logo.jpg' );
	}

	/**
	 * Whether a custom logo is active.
	 *
	 * @return bool
	 */
	public static function has_custom_logo() {
		return self::logo_id() > 0;
	}

	/**
	 * Public brand payload for the app bootstrap.
	 *
	 * @return array
	 */
	public static function payload() {
		return array(
			'name'        => self::name(),
			'short_name'  => self::short_name(),
			'tagline'     => self::tagline(),
			'product'     => self::product_name(),
			'logo'        => self::logo_url(),
			'custom_logo' => self::has_custom_logo(),
		);
	}

	/**
	 * Stores an uploaded logo in the WordPress media library and activates it.
	 *
	 * @param array $file A $_FILES-style array.
	 * @return int|WP_Error New attachment id.
	 */
	public static function store_logo( $file ) {
		if ( ! is_array( $file ) || empty( $file['tmp_name'] ) || ! empty( $file['error'] ) ) {
			return new WP_Error( 'logo_missing', 'Choose a logo image to upload.', array( 'status' => 400 ) );
		}
		$path = (string) $file['tmp_name'];
		if ( ! is_file( $path ) || ! is_readable( $path ) ) {
			return new WP_Error( 'logo_missing', 'The uploaded logo file is not readable.', array( 'status' => 400 ) );
		}
		clearstatcache( true, $path );
		$actual_size = filesize( $path );
		if ( false === $actual_size || 0 >= $actual_size ) {
			return new WP_Error( 'logo_missing', 'The uploaded logo file is empty or unreadable.', array( 'status' => 400 ) );
		}
		if ( $actual_size > self::MAX_LOGO_BYTES ) {
			return new WP_Error( 'logo_too_large', 'Logo must be 2 MB or smaller.', array( 'status' => 400 ) );
		}
		// Never trust the client-supplied size; pass the measured size to WordPress as well.
		$file['size'] = (int) $actual_size;
		$allowed      = array(
			'jpg|jpeg|jpe' => 'image/jpeg',
			'png'          => 'image/png',
			'webp'         => 'image/webp',
		);
		$filename = sanitize_file_name( (string) ( $file['name'] ?? '' ) );
		$check    = wp_check_filetype_and_ext( $path, $filename, $allowed );
		$image    = @getimagesize( $path );
		if ( empty( $check['type'] ) || ! in_array( $check['type'], $allowed, true ) || ! is_array( $image ) || empty( $image['mime'] ) || $check['type'] !== $image['mime'] ) { // phpcs:ignore WordPress.PHP.NoSilencedErrors.Discouraged
			return new WP_Error( 'logo_type', 'Logo must be a valid PNG, JPG or WebP image.', array( 'status' => 400 ) );
		}
		require_once ABSPATH . 'wp-admin/includes/file.php';
		require_once ABSPATH . 'wp-admin/includes/image.php';
		$moved = wp_handle_sideload(
			$file,
			array(
				'test_form' => false,
				'mimes'     => $allowed,
			)
		);
		if ( ! empty( $moved['error'] ) ) {
			return new WP_Error( 'logo_upload_failed', (string) $moved['error'], array( 'status' => 500 ) );
		}
		$att = wp_insert_attachment(
			array(
				'post_mime_type' => $moved['type'],
				'post_title'     => self::name() . ' logo',
				'post_status'    => 'inherit',
			),
			$moved['file']
		);
		if ( is_wp_error( $att ) || ! $att ) {
			if ( ! empty( $moved['file'] ) && is_file( $moved['file'] ) ) {
				wp_delete_file( $moved['file'] );
			}
			return new WP_Error( 'logo_attach_failed', 'Logo could not be saved to the media library.', array( 'status' => 500 ) );
		}
		wp_update_attachment_metadata( $att, wp_generate_attachment_metadata( $att, $moved['file'] ) );
		return (int) $att;
	}

	/**
	 * Persists one brand setting (audited by the caller).
	 *
	 * @param string $key   Setting key.
	 * @param string $value Setting value.
	 * @return bool
	 */
	public static function save_setting( $key, $value ) {
		global $wpdb;
		$limits = array(
			'business_name' => 120,
			'brand_short_name' => 24,
			'tagline' => 180,
			'brand_logo_id' => 20,
		);
		if ( ! is_string( $key ) || ! isset( $limits[ $key ] ) ) {
			return false;
		}
		$value = sanitize_text_field( (string) $value );
		if ( strlen( $value ) > $limits[ $key ] ) {
			return false;
		}
		return false !== Stockland_DB::execute_query(
			$wpdb->prepare(
				'INSERT INTO %i (setting_key,setting_value,updated_by) VALUES(%s,%s,%d) ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value),updated_by=VALUES(updated_by)',
				Stockland_DB::table( 'settings' ),
				$key,
				$value,
				get_current_user_id()
			)
		);
	}
	/**
	 * Add the editable organisation identity to the authenticated app bootstrap.
	 *
	 * @param mixed           $response REST response.
	 * @param WP_REST_Server  $server REST server.
	 * @param WP_REST_Request $request REST request.
	 * @return mixed Updated REST response.
	 */
	public static function filter_bootstrap_response( $response, $server, $request ) {
		if ( ! $request instanceof WP_REST_Request || 'GET' !== strtoupper( $request->get_method() ) || false === strpos( (string) $request->get_route(), '/app/bootstrap' ) || is_wp_error( $response ) || ! $response instanceof WP_REST_Response ) {
			return $response;
		}
		$data = $response->get_data();
		if ( ! is_array( $data ) ) {
			return $response;
		}
		$brand = self::payload();
		$settings = isset( $data['settings'] ) && is_array( $data['settings'] ) ? $data['settings'] : array();
		$settings['business_name'] = $brand['name'];
		$settings['brand_short_name'] = $brand['short_name'];
		$settings['tagline'] = $brand['tagline'];
		$settings['brand_logo'] = $brand['logo'];
		$settings['brand_logo_custom'] = $brand['custom_logo'];
		$data['settings'] = $settings;
		$data['brand'] = $brand;
		$response->set_data( $data );
		return $response;
	}

}


// Keep brand data in the same authenticated bootstrap used by the ERP frontend.
add_filter( 'rest_post_dispatch', array( 'Stockland_Brand', 'filter_bootstrap_response' ), 10, 3 );
