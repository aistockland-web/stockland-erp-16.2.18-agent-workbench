<?php
/**
 * Owner-approved ERP SOP catalogue with editable, version-controlled Word documents.
 *
 * General operating procedures are distinct from private employee records. The Owner
 * approved the 24 supplied SOPs; publishing a revision is therefore an authorized
 * document-maintenance action, not a second approval or legal-evidence workflow.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Stockland_REST_SOP_Library extends Stockland_REST_Base {
	public function __construct() {
		add_action( 'stockland_register_rest_routes', array( $this, 'register_routes' ) );
	}

	public function register_routes() {
		$ns = self::NAMESPACE_V1;
		register_rest_route( $ns, '/hr/sops', array(
			'methods'             => 'GET',
			'callback'            => array( $this, 'list_sops' ),
			'permission_callback' => array( $this, 'can_view_sops' ),
		) );
		register_rest_route( $ns, '/hr/sops/(?P<code>STK-ERP-SOP-[0-9]{3})/content', array(
			'methods'             => 'GET',
			'callback'            => array( $this, 'sop_content' ),
			'permission_callback' => array( $this, 'can_view_sops' ),
		) );
		register_rest_route( $ns, '/hr/sops/(?P<code>STK-ERP-SOP-[0-9]{3})/history', array(
			'methods'             => 'GET',
			'callback'            => array( $this, 'sop_history' ),
			'permission_callback' => array( $this, 'can_view_sops' ),
		) );
		register_rest_route( $ns, '/hr/sops/(?P<code>STK-ERP-SOP-[0-9]{3})/revise', array(
			'methods'             => 'POST',
			'callback'            => array( $this, 'revise_sop' ),
			'permission_callback' => array( $this, 'can_manage_sops' ),
		) );
		register_rest_route( $ns, '/hr/sops/(?P<code>STK-ERP-SOP-[0-9]{3})/download', array(
			'methods'             => 'GET',
			'callback'            => array( $this, 'download_sop' ),
			'permission_callback' => array( $this, 'can_view_sops' ),
		) );
	}

	public function can_view_sops() {
		if ( current_user_can( 'manage_options' ) || Stockland_Authority::can_view_hr() || Stockland_Authority::can_view_payroll() ) {
			return true;
		}
		return new WP_Error( 'stockland_sop_forbidden', 'HR or Payroll viewing permission is required.', array( 'status' => 403 ) );
	}

	public function can_manage_sops() {
		if ( Stockland_Authority::can_manage_hr() ) {
			return true;
		}
		return new WP_Error( 'stockland_sop_edit_forbidden', 'Owner or Management HR document-management permission is required.', array( 'status' => 403 ) );
	}

	private function table() {
		return Stockland_DB::table( 'hr_resources' );
	}

	private function error( $code, $message, $status = 409 ) {
		return new WP_Error( $code, $message, array( 'status' => $status ) );
	}

	private function manifest() {
		$path = trailingslashit( STOCKLAND_PLUGIN_DIR ) . 'resources/erp-sops/manifest.json';
		if ( ! is_file( $path ) || ! is_readable( $path ) ) {
			return $this->error( 'stockland_sop_manifest_unavailable', 'The ERP SOP catalogue is not installed.', 503 );
		}
		$raw  = file_get_contents( $path ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents -- Bundled read-only manifest.
		$data = is_string( $raw ) ? json_decode( $raw, true ) : null;
		if ( ! is_array( $data ) || empty( $data['documents'] ) || ! is_array( $data['documents'] ) ) {
			return $this->error( 'stockland_sop_manifest_invalid', 'The ERP SOP catalogue manifest could not be verified.', 503 );
		}
		return $data;
	}

	private function bundle_file( $doc ) {
		if ( ! is_array( $doc ) || empty( $doc['file'] ) || empty( $doc['sha256'] ) || empty( $doc['download_filename'] ) ) {
			return $this->error( 'stockland_sop_entry_invalid', 'The SOP catalogue entry is incomplete.', 503 );
		}
		$payload_name  = (string) $doc['file'];
		$download_name = (string) $doc['download_filename'];
		if ( ! preg_match( '/\Apayloads\/STK_ERP_SOP_[0-9]{3}(?:_[A-Za-z0-9_-]+)?\.php\z/i', $payload_name )
			|| ! preg_match( '/\ASTK_ERP_SOP_[0-9]{3}(?:_[A-Za-z0-9_-]+)?\.docx\z/i', $download_name )
			|| ! preg_match( '/\A[a-f0-9]{64}\z/i', (string) $doc['sha256'] ) ) {
			return $this->error( 'stockland_sop_entry_invalid', 'The SOP payload or integrity reference is invalid.', 503 );
		}
		$root = realpath( trailingslashit( STOCKLAND_PLUGIN_DIR ) . 'resources/erp-sops' );
		$file = $root ? realpath( $root . DIRECTORY_SEPARATOR . $payload_name ) : false;
		if ( ! $root || ! $file || 0 !== strpos( $file, $root . DIRECTORY_SEPARATOR ) || ! is_file( $file ) || ! is_readable( $file ) ) {
			return $this->error( 'stockland_sop_file_missing', 'The controlled SOP payload is not available.', 404 );
		}
		// Payload files return base64 bytes only when included by this controlled server endpoint.
		$encoded  = include $file;
		$contents = is_string( $encoded ) ? base64_decode( $encoded, true ) : false;
		if ( ! is_string( $contents ) || '' === $contents ) {
			return $this->error( 'stockland_sop_payload_invalid', 'The SOP payload could not be decoded.', 503 );
		}
		$actual = hash( 'sha256', $contents );
		if ( ! hash_equals( strtolower( (string) $doc['sha256'] ), strtolower( $actual ) )
			|| ( isset( $doc['bytes'] ) && (int) $doc['bytes'] !== strlen( $contents ) ) ) {
			return $this->error( 'stockland_sop_hash_mismatch', 'The SOP document failed its integrity check; import or download was refused.', 409 );
		}
		return array(
			'contents' => $contents,
			'filename' => sanitize_file_name( $download_name ),
			'sha256'   => $actual,
			'bytes'    => strlen( $contents ),
		);
	}

	/**
	 * Idempotently transfers the 24 Owner-approved bundled DOCX files to the encrypted
	 * HR document vault. This imports the already-approved decision; it does not create
	 * an additional approval task or require legal evidence for general ERP procedures.
	 */
	private function import_owner_approved_sops( $data ) {
		if ( ! class_exists( 'Stockland_HR' ) || ! Stockland_HR::is_schema_ready() || ! Stockland_DB::table_exists( $this->table() ) ) {
			return $this->error( 'stockland_sop_storage_unavailable', 'The HR document store must be available before the approved SOP library can be initialized.', 409 );
		}
		$audit_table = Stockland_DB::table( 'audit_logs' );
		if ( ! Stockland_DB::table_exists( $audit_table ) ) {
			return $this->error( 'stockland_sop_audit_unavailable', 'The ERP audit chain is unavailable; no SOP documents were imported.', 503 );
		}
		global $wpdb;
		foreach ( $data['documents'] as $doc ) {
			if ( ! is_array( $doc ) || empty( $doc['id'] ) || ! preg_match( '/\ASTK-ERP-SOP-[0-9]{3}\z/', (string) $doc['id'] ) ) {
				continue;
			}
			$code = (string) $doc['id'];
			$existing = Stockland_DB::read_var( $wpdb->prepare(
				'SELECT id FROM %i WHERE resource_type=%s AND resource_code=%s LIMIT 1',
				$this->table(),
				'SOP',
				$code
			) );
			if ( $existing ) {
				continue;
			}
			$bundle = $this->bundle_file( $doc );
			if ( is_wp_error( $bundle ) ) {
				return $bundle;
			}
			$stored = Stockland_HR_Private_Vault::store_content( $bundle['contents'], $bundle['filename'] );
			if ( is_wp_error( $stored ) ) {
				return $stored;
			}
			$actor = max( 1, (int) get_current_user_id() );
			$row = array(
				'resource_code'         => $code,
				'title'                 => sanitize_text_field( $doc['title'] ?? $code ),
				'description'           => sanitize_textarea_field( $doc['summary'] ?? 'Owner-approved Stockland ERP operating procedure.' ),
				'role_code'              => 'ALL',
				'language_code'          => sanitize_text_field( $doc['language'] ?? 'am-ET' ),
				'resource_type'          => 'SOP',
				'version_label'          => sanitize_text_field( $doc['document_version'] ?? 'v1.0' ),
				'supersedes_resource_id' => null,
				'private_file_ref'       => $stored['private_file_ref'],
				'file_sha256'            => $stored['file_sha256'],
				'file_name'              => $stored['file_name'],
				'mime_type'              => $stored['mime_type'],
				'status'                 => 'APPROVED',
				'created_by'             => $actor,
				'approved_by'            => null,
				'approved_at'            => null,
			);
			if ( false === Stockland_DB::insert_record( $this->table(), $row ) ) {
				Stockland_HR_Private_Vault::delete( $stored['private_file_ref'] );
				$duplicate = Stockland_DB::read_var( $wpdb->prepare(
					'SELECT id FROM %i WHERE resource_type=%s AND resource_code=%s LIMIT 1',
					$this->table(),
					'SOP',
					$code
				) );
				if ( $duplicate ) {
					continue;
				}
				return $this->error( 'stockland_sop_import_failed', 'An approved SOP could not be registered in the ERP document library.', 409 );
			}
			$id = (int) $wpdb->insert_id;
			$logged = Stockland_Audit::log(
				$actor,
				null,
				'ERP_SOP_APPROVED_IMPORT',
				$code,
				1,
				null,
				$stored['file_sha256'],
				'Owner-approved SOP imported from the controlled Amharic manifest; no additional approval required.',
				$code,
				null
			);
			if ( ! $logged ) {
				Stockland_DB::delete_record( $this->table(), array( 'id' => $id ) );
				Stockland_HR_Private_Vault::delete( $stored['private_file_ref'] );
				return $this->error( 'stockland_sop_import_audit_failed', 'The SOP import was rolled back because its audit event could not be recorded.', 503 );
			}
		}
		return true;
	}

	private function sop_pattern( $code ) {
		global $wpdb;
		return $wpdb->esc_like( $code . '-R' ) . '%';
	}

	private function current_sop_row( $code ) {
		global $wpdb;
		return Stockland_DB::read_row(
			$wpdb->prepare(
				"SELECT * FROM %i WHERE resource_type='SOP' AND (resource_code=%s OR resource_code LIKE %s) AND status='APPROVED' ORDER BY id DESC LIMIT 1",
				$this->table(),
				$code,
				$this->sop_pattern( $code )
			),
			ARRAY_A
		);
	}

	private function resolve_sop_file( $row ) {
		if ( ! is_array( $row ) || empty( $row['private_file_ref'] ) || empty( $row['file_sha256'] ) ) {
			return $this->error( 'stockland_sop_resource_invalid', 'The selected SOP version is incomplete.', 409 );
		}
		$file = Stockland_HR_Private_Vault::resolve( (string) $row['private_file_ref'], (string) $row['file_sha256'] );
		if ( is_wp_error( $file ) ) {
			return $file;
		}
		$contents = file_get_contents( $file['path'] );
		if ( ! is_string( $contents ) || '' === $contents ) {
			return $this->error( 'stockland_sop_read_failed', 'The approved SOP file could not be read from the private vault.', 500 );
		}
		return array(
			'contents' => $contents,
			'filename' => (string) $row['file_name'],
			'sha256'   => (string) $row['file_sha256'],
			'bytes'    => strlen( $contents ),
		);
	}

	public function list_sops() {
		$data = $this->manifest();
		if ( is_wp_error( $data ) ) {
			return $data;
		}
		$imported = $this->import_owner_approved_sops( $data );
		if ( is_wp_error( $imported ) ) {
			return $imported;
		}
		$items = array();
		foreach ( $data['documents'] as $doc ) {
			if ( ! is_array( $doc ) || empty( $doc['id'] ) || ! preg_match( '/\ASTK-ERP-SOP-[0-9]{3}\z/', (string) $doc['id'] ) ) {
				continue;
			}
			$code = (string) $doc['id'];
			$row = $this->current_sop_row( $code );
			$items[] = array(
				'id'           => sanitize_text_field( $code ),
				'title'        => sanitize_text_field( $row['title'] ?? ( $doc['title'] ?? $code ) ),
				'owner'        => sanitize_text_field( $doc['owner'] ?? 'Process owner' ),
				'approver'     => 'Stockland Owner (approved baseline)',
				'version'      => sanitize_text_field( $row['version_label'] ?? ( $doc['document_version'] ?? 'v1.0' ) ),
				'status'       => $row ? 'APPROVED' : 'UNAVAILABLE',
				'language'     => sanitize_text_field( $row['language_code'] ?? ( $doc['language'] ?? 'am-ET' ) ),
				'summary'      => sanitize_text_field( $row['description'] ?? ( $doc['summary'] ?? '' ) ),
				'downloadable' => (bool) $row,
				'editable'     => (bool) $row && Stockland_HR_Document_Text::docx_supported() && Stockland_Authority::can_manage_hr(),
			);
		}
		return rest_ensure_response( array(
			'items'  => $items,
			'count'  => count( $items ),
			'status' => 'OWNER_APPROVED',
			'note'   => 'The 24 supplied ERP SOPs are Owner-approved. Revisions publish as new controlled versions and retain the prior version; no second SOP approval or legal-evidence submission is required.',
		) );
	}

	public function sop_content( WP_REST_Request $request ) {
		$code = sanitize_text_field( (string) $request->get_param( 'code' ) );
		$row = $this->current_sop_row( $code );
		if ( ! $row ) {
			return $this->error( 'stockland_sop_not_found', 'The approved SOP was not found in the ERP document library.', 404 );
		}
		$file = $this->resolve_sop_file( $row );
		if ( is_wp_error( $file ) ) {
			return $file;
		}
		$temp = tempnam( sys_get_temp_dir(), 'stockland-sop-read-' );
		if ( false === $temp ) {
			return $this->error( 'stockland_sop_temp_failed', 'A protected document-read temporary file could not be created.', 503 );
		}
		if ( ! @chmod( $temp, 0600 ) || false === file_put_contents( $temp, $file['contents'], LOCK_EX ) ) {
			wp_delete_file( $temp );
			return $this->error( 'stockland_sop_temp_failed', 'The document text could not be prepared safely.', 500 );
		}
		$ext = strtolower( pathinfo( $file['filename'], PATHINFO_EXTENSION ) );
		$document = Stockland_HR_Document_Text::extract( $temp, $ext );
		wp_delete_file( $temp );
		if ( ! Stockland_Audit::log( get_current_user_id(), null, 'ERP_SOP_CONTENT_OPENED', $code, 1, null, $file['sha256'], 'Owner-approved SOP opened in the ERP document editor.', $code, null ) ) {
			return $this->error( 'stockland_sop_audit_failed', 'The SOP was not opened because its access audit could not be recorded.', 503 );
		}
		return rest_ensure_response( array(
			'id'            => $code,
			'resource_id'   => (int) $row['id'],
			'title'         => (string) $row['title'],
			'file_name'     => (string) $row['file_name'],
			'version_label' => (string) $row['version_label'],
			'status'        => (string) $row['status'],
			'format'        => $ext,
			'editable'      => (bool) $document['editable'],
			'text'          => (string) $document['text'],
			'note'           => 'Amharic and English Unicode are supported. Use headings, emphasis, lists and tables; Word downloads are generated server-side. Publishing creates the next approved revision and retains prior versions.',
		) );
	}

	public function sop_history( WP_REST_Request $request ) {
		global $wpdb;
		$code = sanitize_text_field( (string) $request->get_param( 'code' ) );
		$rows = Stockland_DB::read_results(
			$wpdb->prepare(
				"SELECT id,resource_code,title,version_label,file_sha256,status,created_by,approved_at,created_at FROM %i WHERE resource_type='SOP' AND (resource_code=%s OR resource_code LIKE %s) ORDER BY id DESC",
				$this->table(),
				$code,
				$this->sop_pattern( $code )
			),
			ARRAY_A
		);
		$items = array();
		foreach ( (array) $rows as $row ) {
			$user = ! empty( $row['created_by'] ) ? get_userdata( (int) $row['created_by'] ) : false;
			$items[] = array(
				'id'          => (int) $row['id'],
				'version'     => (string) $row['version_label'],
				'title'       => (string) $row['title'],
				'status'      => (string) $row['status'],
				'created_by'  => $user ? (string) $user->display_name : 'System migration',
				'created_at'  => (string) $row['created_at'],
				'approved_at' => (string) ( $row['approved_at'] ?? '' ),
				'sha256'      => (string) $row['file_sha256'],
			);
		}
		return rest_ensure_response( array( 'code' => $code, 'items' => $items, 'count' => count( $items ) ) );
	}

	public function revise_sop( WP_REST_Request $request ) {
		$code = sanitize_text_field( (string) $request->get_param( 'code' ) );
		$parent = $this->current_sop_row( $code );
		if ( ! $parent ) {
			return $this->error( 'stockland_sop_not_found', 'The current approved SOP was not found.', 404 );
		}
		$params = $request->get_json_params();
		$params = is_array( $params ) ? $params : array();
		$title = sanitize_text_field( (string) ( $params['title'] ?? $parent['title'] ) );
		$version = sanitize_text_field( (string) ( $params['version_label'] ?? '' ) );
		$content = isset( $params['content'] ) && is_string( $params['content'] ) ? Stockland_HR_Document_Text::normalise( $params['content'] ) : '';
		$description = sanitize_textarea_field( (string) ( $params['description'] ?? $parent['description'] ?? '' ) );
		$length = function_exists( 'mb_strlen' ) ? mb_strlen( $content, 'UTF-8' ) : strlen( $content );
		if ( '' === trim( $title ) || '' === trim( $version ) || ! preg_match( '/\A[A-Za-z0-9][A-Za-z0-9._-]{0,39}\z/', $version ) || $version === (string) $parent['version_label'] ) {
			return $this->error( 'stockland_sop_version_invalid', 'Enter a new document version label, such as 1.1 or 2.0.', 400 );
		}
		if ( '' === trim( $content ) || $length > Stockland_HR_Document_Text::MAX_CHARS ) {
			return $this->error( 'stockland_sop_content_invalid', 'Document content must not be empty and may not exceed 200,000 characters.', 400 );
		}
		$previous = $this->resolve_sop_file( $parent );
		if ( is_wp_error( $previous ) ) {
			return $previous;
		}
		$temp = tempnam( sys_get_temp_dir(), 'stockland-sop-compare-' );
		if ( false === $temp || ! @chmod( $temp, 0600 ) || false === file_put_contents( $temp, $previous['contents'], LOCK_EX ) ) {
			if ( is_string( $temp ) && is_file( $temp ) ) {
				wp_delete_file( $temp );
			}
			return $this->error( 'stockland_sop_temp_failed', 'The current version could not be compared safely.', 503 );
		}
		$old_text = Stockland_HR_Document_Text::extract( $temp, strtolower( pathinfo( $previous['filename'], PATHINFO_EXTENSION ) ) );
		wp_delete_file( $temp );
		if ( ! empty( $old_text['editable'] ) && Stockland_HR_Document_Text::normalise( $old_text['text'] ) === $content && $title === (string) $parent['title'] ) {
			return $this->error( 'stockland_sop_no_changes', 'No changes were detected. Edit the document before publishing a new version.', 409 );
		}
		$bytes = Stockland_HR_Document_Text::build_docx( $content );
		if ( is_wp_error( $bytes ) ) {
			return $bytes;
		}
		$filename = 'STK_ERP_SOP_' . substr( $code, -3 ) . '.docx';
		$stored = Stockland_HR_Private_Vault::store_content( $bytes, $filename );
		if ( is_wp_error( $stored ) ) {
			return $stored;
		}
		$new_code = $code . '-R' . $version;
		global $wpdb;
		// duplicate SOP version labels are rejected before opening a database transaction or replacing the current approved version.
		if ( Stockland_DB::read_var( $wpdb->prepare( 'SELECT id FROM %i WHERE resource_type=%s AND resource_code=%s LIMIT 1', $this->table(), 'SOP', $new_code ) ) ) {
			Stockland_HR_Private_Vault::delete( $stored['private_file_ref'] );
			return $this->error( 'stockland_sop_version_exists', 'That version number already exists in the document history. Use the next version number.', 400 );
		}
		if ( false === Stockland_DB::execute_query( 'START TRANSACTION' ) ) {
			Stockland_HR_Private_Vault::delete( $stored['private_file_ref'] );
			return $this->error( 'stockland_sop_transaction_failed', 'The ERP could not begin the document revision transaction.', 500 );
		}
		try {
			$locked = Stockland_DB::read_row( $wpdb->prepare( "SELECT * FROM %i WHERE id=%d AND resource_type='SOP' FOR UPDATE", $this->table(), (int) $parent['id'] ), ARRAY_A );
			if ( ! $locked || 'APPROVED' !== (string) $locked['status'] ) {
				throw new RuntimeException( 'The current SOP version changed while you were editing. Refresh and apply the revision to the latest version.' );
			}
			$actor = (int) get_current_user_id();
			$new_row = array(
				'resource_code'         => $new_code,
				'title'                 => $title,
				'description'           => $description,
				'role_code'              => (string) $parent['role_code'],
				'language_code'          => (string) $parent['language_code'],
				'resource_type'          => 'SOP',
				'version_label'          => $version,
				'supersedes_resource_id' => (int) $parent['id'],
				'private_file_ref'       => $stored['private_file_ref'],
				'file_sha256'            => $stored['file_sha256'],
				'file_name'              => $stored['file_name'],
				'mime_type'              => $stored['mime_type'],
				'status'                 => 'APPROVED',
				'created_by'             => $actor,
				'approved_by'            => $actor,
				'approved_at'            => current_time( 'mysql' ),
			);
			if ( false === Stockland_DB::insert_record( $this->table(), $new_row ) ) {
				throw new RuntimeException( 'The new SOP version could not be saved.' );
			}
			$new_id = (int) $wpdb->insert_id;
			if ( 1 !== Stockland_DB::update_record( $this->table(), array( 'status' => 'SUPERSEDED' ), array( 'id' => (int) $parent['id'], 'status' => 'APPROVED' ) ) ) {
				throw new RuntimeException( 'The prior SOP version could not be preserved as superseded.' );
			}
			if ( ! Stockland_Audit::log( $actor, null, 'ERP_SOP_REVISION_PUBLISHED', $code, 1, $parent['file_sha256'], $stored['file_sha256'], 'Owner/Management published an approved SOP revision; the previous version remains in history.', $new_code, null ) ) {
				throw new RuntimeException( 'The revision audit event could not be recorded.' );
			}
			if ( ! Stockland_Audit::log( $actor, null, 'ERP_SOP_VERSION_SUPERSEDED', $code, 1, 'APPROVED', 'SUPERSEDED', 'Prior approved SOP version retained in immutable revision history.', $code, null ) ) {
				throw new RuntimeException( 'The prior-version audit event could not be recorded.' );
			}
			if ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
				throw new RuntimeException( 'The SOP revision transaction could not be committed.' );
			}
			return rest_ensure_response( array(
				'id'           => $new_id,
				'code'         => $code,
				'version_label'=> $version,
				'status'       => 'APPROVED',
				'file_sha256'  => $stored['file_sha256'],
				'message'      => 'Revision published as the current approved SOP. The previous version remains available in Version History.',
			) );
		} catch ( Throwable $e ) {
			Stockland_DB::execute_query( 'ROLLBACK' );
			Stockland_HR_Private_Vault::delete( $stored['private_file_ref'] );
			return $this->error( 'stockland_sop_revision_failed', $e->getMessage(), 409 );
		}
	}

	public function download_sop( WP_REST_Request $request ) {
		$code = sanitize_text_field( (string) $request->get_param( 'code' ) );
		$version_id = absint( $request->get_param( 'version_id' ) );
		global $wpdb;
		if ( $version_id > 0 ) {
			$row = Stockland_DB::read_row(
				$wpdb->prepare(
					"SELECT * FROM %i WHERE id=%d AND resource_type='SOP' AND (resource_code=%s OR resource_code LIKE %s) AND status IN ('APPROVED','SUPERSEDED') LIMIT 1",
					$this->table(),
					$version_id,
					$code,
					$this->sop_pattern( $code )
				),
				ARRAY_A
			);
		} else {
			$row = $this->current_sop_row( $code );
		}
		if ( ! $row ) {
			return $this->error( 'stockland_sop_not_found', 'The requested approved SOP version was not found.', 404 );
		}
		$file = $this->resolve_sop_file( $row );
		if ( is_wp_error( $file ) ) {
			return $file;
		}
		if ( ! Stockland_Audit::log( get_current_user_id(), null, 'ERP_SOP_DOWNLOAD', $code, 1, null, $file['sha256'], 'Controlled ERP SOP downloaded from the encrypted document vault.', (string) $row['resource_code'], null ) ) {
			return $this->error( 'stockland_sop_audit_failed', 'The document was not served because the download audit event could not be recorded.', 503 );
		}
		if ( headers_sent() ) {
			return $this->error( 'stockland_sop_headers_sent', 'The document response could not be prepared.', 500 );
		}
		nocache_headers();
		status_header( 200 );
		header( 'Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document' );
		header( 'Content-Disposition: attachment; filename="' . sanitize_file_name( $file['filename'] ) . '"' );
		header( 'Content-Length: ' . strlen( $file['contents'] ) );
		header( 'X-Content-Type-Options: nosniff' );
		header( 'X-Robots-Tag: noindex, nofollow', true );
		echo $file['contents']; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- Authenticated server-generated DOCX response.
		exit;
	}
}
