<?php
/**
 * Installation-local white-label presentation identity.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

final class Stockland_Branding {
	const DEFAULT_ERP_NAME = 'Stockland ERP';
	const DEFAULT_COMPANY_NAME = 'Stockland Ethiopia';
	const DEFAULT_TAGLINE = 'Global Brands. Local Access.';
	const LOGO_SETTING = 'brand_logo_attachment_id';

	/** Register the same-origin, settings-authorized logo endpoint. */
	public static function boot() {
		add_action( 'rest_api_init', array( __CLASS__, 'register_routes' ) );
	}

	public static function erp_name() {
		$value = trim( (string) Stockland_DB::get_setting( 'erp_display_name', self::DEFAULT_ERP_NAME ) );
		return '' !== $value ? $value : self::DEFAULT_ERP_NAME;
	}

	public static function company_name() {
		$value = trim( (string) Stockland_DB::get_setting( 'business_name', self::DEFAULT_COMPANY_NAME ) );
		return '' !== $value ? $value : self::DEFAULT_COMPANY_NAME;
	}

	public static function tagline() {
		return trim( (string) Stockland_DB::get_setting( 'tagline', self::DEFAULT_TAGLINE ) );
	}

	/** Return an installation-local Media Library logo or the packaged default. */
	public static function logo_url() {
		$attachment_id = absint( Stockland_DB::get_setting( self::LOGO_SETTING, '0' ) );
		if ( $attachment_id && 'attachment' === get_post_type( $attachment_id ) ) {
			$url = wp_get_attachment_image_url( $attachment_id, 'full' );
			if ( is_string( $url ) && '' !== $url ) {
				return esc_url_raw( $url );
			}
		}
		return esc_url_raw( STOCKLAND_PLUGIN_URL . 'assets/stockland-logo.jpg' );
	}

	/** Use the installation logo for PWA installation when one is configured. */
	public static function pwa_icons() {
		$attachment_id = absint( Stockland_DB::get_setting( self::LOGO_SETTING, '0' ) );
		if ( $attachment_id && 'attachment' === get_post_type( $attachment_id ) ) {
			$metadata = wp_get_attachment_metadata( $attachment_id );
			$mime     = get_post_mime_type( $attachment_id );
			$width    = is_array( $metadata ) ? absint( $metadata['width'] ?? 0 ) : 0;
			$height   = is_array( $metadata ) ? absint( $metadata['height'] ?? 0 ) : 0;
			if ( $width >= 32 && $height >= 32 && in_array( $mime, array( 'image/png', 'image/jpeg', 'image/webp' ), true ) ) {
				return array(
					array(
						'src'     => self::logo_url(),
						'sizes'   => $width . 'x' . $height,
						'type'    => $mime,
						'purpose' => 'any',
					),
				);
			}
		}
		return array(
			array(
				'src'     => STOCKLAND_PLUGIN_URL . 'assets/icon-192.png',
				'sizes'   => '192x192',
				'type'    => 'image/png',
				'purpose' => 'any',
			),
			array(
				'src'     => STOCKLAND_PLUGIN_URL . 'assets/icon-512.png',
				'sizes'   => '512x512',
				'type'    => 'image/png',
				'purpose' => 'any',
			),
			array(
				'src'     => STOCKLAND_PLUGIN_URL . 'assets/icon-512-maskable.png',
				'sizes'   => '512x512',
				'type'    => 'image/png',
				'purpose' => 'maskable',
			),
		);
	}

	public static function client_config() {
		return array(
			'erp_display_name' => self::erp_name(),
			'business_name'    => self::company_name(),
			'tagline'          => self::tagline(),
			'logo'             => self::logo_url(),
		);
	}

	public static function register_routes() {
		register_rest_route(
			'stockland/v16',
			'/app/branding/logo',
			array(
				'methods'             => WP_REST_Server::CREATABLE,
				'callback'            => array( __CLASS__, 'upload_logo' ),
				'permission_callback' => array( __CLASS__, 'settings_permission' ),
			)
		);
	}

	public static function settings_permission() {
		if ( ! is_user_logged_in() ) {
			return new WP_Error( 'stockland_branding_login_required', 'Sign in to Stockland ERP first.', array( 'status' => 401 ) );
		}
		if ( ! current_user_can( 'stockland_manage_settings' ) ) {
			return new WP_Error( 'stockland_branding_forbidden', 'You are not allowed to change installation branding.', array( 'status' => 403 ) );
		}
		return true;
	}

	/** Upload a verified raster image and save its attachment ID through audited ERP settings. */
	public static function upload_logo( WP_REST_Request $request ) {
		$user_id = get_current_user_id();
		$remove = rest_sanitize_boolean( $request->get_param( 'remove_logo' ) );
		if ( $remove ) {
			$saved = Stockland_Settings::update( self::LOGO_SETTING, '0', $user_id );
			if ( is_wp_error( $saved ) ) { return $saved; }
			return rest_ensure_response( array(
				'logo'    => self::logo_url(),
				'removed' => true,
				'message' => 'The packaged default logo is now in use.',
			) );
		}

		$files = $request->get_file_params();
		$file = isset( $files['logo'] ) && is_array( $files['logo'] ) ? $files['logo'] : null;
		if ( ! $file || empty( $file['tmp_name'] ) || ! is_uploaded_file( $file['tmp_name'] ) ) {
			return new WP_Error( 'stockland_branding_file_missing', 'Choose a logo image to upload.', array( 'status' => 400 ) );
		}
		if ( ! empty( $file['error'] ) || empty( $file['size'] ) || (int) $file['size'] > 5 * MB_IN_BYTES ) {
			return new WP_Error( 'stockland_branding_file_size', 'Logo images must be smaller than 5 MB.', array( 'status' => 400 ) );
		}
		$allowed = array(
			'png'  => 'image/png',
			'jpg'  => 'image/jpeg',
			'jpeg' => 'image/jpeg',
			'webp' => 'image/webp',
		);
		$image = @getimagesize( $file['tmp_name'] );
		if ( ! is_array( $image ) || empty( $image['mime'] ) || ! in_array( $image['mime'], array( 'image/png', 'image/jpeg', 'image/webp' ), true ) ) {
			return new WP_Error( 'stockland_branding_image_type', 'Only valid PNG, JPEG or WebP logo images are supported. SVG and other active content are not accepted.', array( 'status' => 400 ) );
		}
		$width = (int) ( $image[0] ?? 0 );
		$height = (int) ( $image[1] ?? 0 );
		if ( $width < 32 || $height < 32 || $width > 5000 || $height > 3000 ) {
			return new WP_Error( 'stockland_branding_image_dimensions', 'Logo dimensions must be between 32×32 and 5000×3000 pixels.', array( 'status' => 400 ) );
		}
		$checked = wp_check_filetype_and_ext( $file['tmp_name'], sanitize_file_name( (string) ( $file['name'] ?? '' ) ), $allowed );
		if ( empty( $checked['type'] ) || $checked['type'] !== $image['mime'] ) {
			return new WP_Error( 'stockland_branding_mime_mismatch', 'The selected file extension and actual image content do not match.', array( 'status' => 400 ) );
		}

		require_once ABSPATH . 'wp-admin/includes/file.php';
		require_once ABSPATH . 'wp-admin/includes/image.php';
		require_once ABSPATH . 'wp-admin/includes/media.php';
		$uploaded = wp_handle_upload(
			$file,
			array(
				'test_form' => false,
				'mimes'     => $allowed,
			)
		);
		if ( ! is_array( $uploaded ) || ! empty( $uploaded['error'] ) || empty( $uploaded['file'] ) || empty( $uploaded['url'] ) ) {
			return new WP_Error( 'stockland_branding_upload_failed', is_array( $uploaded ) ? (string) ( $uploaded['error'] ?? 'The logo upload failed.' ) : 'The logo upload failed.', array( 'status' => 500 ) );
		}
		$attachment = array(
			'post_mime_type' => $uploaded['type'],
			'post_title'     => sanitize_text_field( pathinfo( sanitize_file_name( (string) $file['name'] ), PATHINFO_FILENAME ) ),
			'post_content'   => '',
			'post_status'    => 'inherit',
		);
		$attachment_id = wp_insert_attachment( $attachment, $uploaded['file'], 0, true );
		if ( is_wp_error( $attachment_id ) || ! $attachment_id ) {
			wp_delete_file( $uploaded['file'] );
			return is_wp_error( $attachment_id ) ? $attachment_id : new WP_Error( 'stockland_branding_attachment_failed', 'The logo could not be added to the Media Library.', array( 'status' => 500 ) );
		}
		$metadata = wp_generate_attachment_metadata( $attachment_id, $uploaded['file'] );
		if ( is_array( $metadata ) ) {
			wp_update_attachment_metadata( $attachment_id, $metadata );
		}
		$saved = Stockland_Settings::update( self::LOGO_SETTING, (string) $attachment_id, $user_id );
		if ( is_wp_error( $saved ) ) {
			wp_delete_attachment( $attachment_id, true );
			return $saved;
		}
		return rest_ensure_response( array(
			'logo'          => self::logo_url(),
			'attachment_id' => (int) $attachment_id,
			'removed'       => false,
			'message'       => 'Company logo uploaded and saved to installation branding settings.',
		) );
	}
}
Stockland_Branding::boot();
