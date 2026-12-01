<?php
/**
 * Bounded multimodal attachment intake for the live ERP assistant.
 *
 * Files stay request-scoped in memory and are sent only to the selected
 * server-side provider adapter. They are not published to WordPress Media.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

class Stockland_Agent_Attachment_Intake {
	const MAX_FILES = 6;
	const MAX_FILE_BYTES = 5 * 1024 * 1024;
	const MAX_TOTAL_BYTES = 8 * 1024 * 1024;

	private static function extension_mime_map() {
		return array(
			'pdf' => array( 'application/pdf' ),
			'png' => array( 'image/png' ),
			'jpg' => array( 'image/jpeg' ),
			'jpeg' => array( 'image/jpeg' ),
			'webp' => array( 'image/webp' ),
			'gif' => array( 'image/gif' ),
			'txt' => array( 'text/plain' ),
			'md' => array( 'text/markdown', 'text/plain' ),
			'csv' => array( 'text/csv', 'text/plain', 'application/csv', 'application/vnd.ms-excel' ),
			'tsv' => array( 'text/tab-separated-values', 'text/plain', 'text/tsv' ),
			'json' => array( 'application/json', 'text/plain' ),
			'xml' => array( 'application/xml', 'text/xml', 'text/plain' ),
			'doc' => array( 'application/msword', 'application/octet-stream' ),
			'docx' => array( 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/zip', 'application/octet-stream' ),
			'rtf' => array( 'application/rtf', 'text/rtf', 'text/plain' ),
			'odt' => array( 'application/vnd.oasis.opendocument.text', 'application/zip', 'application/octet-stream' ),
			'ppt' => array( 'application/vnd.ms-powerpoint', 'application/octet-stream' ),
			'pptx' => array( 'application/vnd.openxmlformats-officedocument.presentationml.presentation', 'application/zip', 'application/octet-stream' ),
			'xls' => array( 'application/vnd.ms-excel', 'application/octet-stream' ),
			'xlsx' => array( 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/zip', 'application/octet-stream' ),
			'mp3' => array( 'audio/mpeg' ),
			'm4a' => array( 'audio/mp4', 'audio/x-m4a' ),
			'wav' => array( 'audio/wav', 'audio/x-wav' ),
			'ogg' => array( 'audio/ogg', 'application/ogg' ),
			'flac' => array( 'audio/flac', 'audio/x-flac' ),
			'mp4' => array( 'video/mp4', 'audio/mp4' ),
			'mov' => array( 'video/quicktime' ),
			'webm' => array( 'video/webm', 'audio/webm' ),
		);
	}

	private static function normalize_files( $files ) {
		$normalized = array();
		if ( ! is_array( $files ) || empty( $files['name'] ) ) { return $normalized; }
		if ( is_array( $files['name'] ) ) {
			foreach ( array_keys( $files['name'] ) as $index ) {
				$normalized[] = array(
					'name' => $files['name'][ $index ] ?? '',
					'type' => $files['type'][ $index ] ?? '',
					'tmp_name' => $files['tmp_name'][ $index ] ?? '',
					'error' => $files['error'][ $index ] ?? UPLOAD_ERR_NO_FILE,
					'size' => $files['size'][ $index ] ?? 0,
				);
			}
		} else {
			$normalized[] = $files;
		}
		return $normalized;
	}

	public static function receive( WP_REST_Request $request ) {
		$file_params = $request->get_file_params();
		$files = isset( $file_params['attachments'] ) ? self::normalize_files( $file_params['attachments'] ) : array();
		if ( empty( $files ) ) { return array(); }
		if ( count( $files ) > self::MAX_FILES ) {
			return new WP_Error( 'stockland_agent_too_many_attachments', 'Attach no more than ' . self::MAX_FILES . ' files in one assistant request.', array( 'status' => 413 ) );
		}
		$accepted = self::extension_mime_map();
		$total = 0;
		$out = array();
		foreach ( $files as $file ) {
			if ( ! is_array( $file ) || UPLOAD_ERR_OK !== (int) ( $file['error'] ?? UPLOAD_ERR_NO_FILE ) ) {
				return new WP_Error( 'stockland_agent_attachment_upload_failed', 'One of the selected files could not be uploaded.', array( 'status' => 400 ) );
			}
			$filename = sanitize_file_name( (string) ( $file['name'] ?? '' ) );
			$extension = strtolower( pathinfo( $filename, PATHINFO_EXTENSION ) );
			$tmp_name = (string) ( $file['tmp_name'] ?? '' );
			$size = (int) ( $file['size'] ?? 0 );
			if ( '' === $filename || '' === $extension || ! isset( $accepted[ $extension ] ) || ! is_file( $tmp_name ) || ! is_readable( $tmp_name ) ) {
				return new WP_Error( 'stockland_agent_attachment_type_rejected', 'A selected file type is not supported by the Stockland assistant.', array( 'status' => 415 ) );
			}
			if ( $size < 1 || $size > self::MAX_FILE_BYTES ) {
				return new WP_Error( 'stockland_agent_attachment_size_rejected', 'Each assistant attachment must be between 1 byte and 5 MB.', array( 'status' => 413 ) );
			}
			$total += $size;
			if ( $total > self::MAX_TOTAL_BYTES ) {
				return new WP_Error( 'stockland_agent_attachment_total_size_rejected', 'The combined attachment size is limited to 8 MB per assistant request.', array( 'status' => 413 ) );
			}
			if ( function_exists( 'is_uploaded_file' ) && ! is_uploaded_file( $tmp_name ) ) {
				return new WP_Error( 'stockland_agent_attachment_not_uploaded', 'The attachment did not arrive through a valid authenticated upload.', array( 'status' => 400 ) );
			}
			if ( ! function_exists( 'finfo_open' ) ) {
				return new WP_Error( 'stockland_agent_attachment_inspection_unavailable', 'Server file-type inspection is unavailable; the file was rejected.', array( 'status' => 503 ) );
			}
			$finfo = finfo_open( FILEINFO_MIME_TYPE );
			$mime = $finfo ? (string) finfo_file( $finfo, $tmp_name ) : '';
			if ( $finfo ) { finfo_close( $finfo ); }
			if ( '' === $mime || ! in_array( $mime, $accepted[ $extension ], true ) ) {
				// Office Open XML is a ZIP container; the extension remains allow-listed.
				if ( ! in_array( $extension, array( 'docx', 'xlsx', 'pptx', 'odt' ), true ) || 'application/zip' !== $mime ) {
					return new WP_Error( 'stockland_agent_attachment_mime_rejected', 'The uploaded file content does not match its permitted file type.', array( 'status' => 415 ) );
				}
			}
			$content_check = self::validate_content( $extension, $tmp_name, $mime );
			if ( is_wp_error( $content_check ) ) {
				return $content_check;
			}
			$bytes = file_get_contents( $tmp_name );
			if ( ! is_string( $bytes ) || strlen( $bytes ) !== $size ) {
				return new WP_Error( 'stockland_agent_attachment_read_failed', 'The uploaded file could not be read completely.', array( 'status' => 400 ) );
			}
			$kind = self::kind_for( $extension, $mime, $filename );
			$out[] = array(
				'filename' => $filename,
				'extension' => $extension,
				'mime_type' => $mime,
				'kind' => $kind,
				'size' => $size,
				'sha256' => hash( 'sha256', $bytes ),
				'base64' => base64_encode( $bytes ),
				'timestamp_ms' => self::frame_timestamp( $filename ),
			);
		}
		return $out;
	}

	/**
	 * Validate internal package structure before passing untrusted files to a
	 * model provider. Archive macros, external links, embedded OLE objects,
	 * path traversal and excessive expanded content are rejected.
	 *
	 * @param string $extension File extension.
	 * @param string $path      Temporary upload path.
	 * @param string $mime      Detected MIME type.
	 * @return true|WP_Error
	 */
	private static function validate_content( $extension, $path, $mime ) {
		$office_packages = array(
			'docx' => array( '[Content_Types].xml', 'word/document.xml' ),
			'xlsx' => array( '[Content_Types].xml', 'xl/workbook.xml' ),
			'pptx' => array( '[Content_Types].xml', 'ppt/presentation.xml' ),
			'odt'  => array( 'mimetype', 'content.xml' ),
		);
		if ( isset( $office_packages[ $extension ] ) ) {
			if ( ! class_exists( 'ZipArchive' ) ) {
				return new WP_Error( 'stockland_agent_office_inspection_unavailable', 'The server cannot safely inspect this Office package.', array( 'status' => 503 ) );
			}
			$zip = new ZipArchive();
			if ( true !== $zip->open( $path, ZipArchive::RDONLY ) ) {
				return new WP_Error( 'stockland_agent_office_package_invalid', 'The Office document package is corrupt or invalid.', array( 'status' => 415 ) );
			}
			try {
				if ( $zip->numFiles < 2 || $zip->numFiles > 256 ) {
					return new WP_Error( 'stockland_agent_office_package_entries', 'The Office document has an unsupported internal file count.', array( 'status' => 413 ) );
				}
				$names = array();
				$expanded_bytes = 0;
				$has_macro_or_external_content = false;
				for ( $index = 0; $index < $zip->numFiles; $index++ ) {
					$stat = $zip->statIndex( $index );
					if ( ! is_array( $stat ) || empty( $stat['name'] ) ) {
						return new WP_Error( 'stockland_agent_office_package_entry', 'An Office document contains an unreadable package entry.', array( 'status' => 415 ) );
					}
					$name = str_replace( '\\', '/', (string) $stat['name'] );
					if ( 0 === strpos( $name, '/' ) || preg_match( '~(^|/)\.\.?(/|$)|^[A-Za-z]:~', $name ) || false !== strpos( $name, "\0" ) ) {
						return new WP_Error( 'stockland_agent_office_package_path', 'An Office document contains an unsafe internal path.', array( 'status' => 415 ) );
					}
					$lower = strtolower( $name );
					foreach ( array( 'vbaproject.bin', '/activex/', '/embeddings/', '/externallinks/', '/oleobjects/', '/scripts/', '/basic/', 'objectreplacements/' ) as $blocked ) {
						if ( false !== strpos( $lower, $blocked ) || 0 === strpos( $lower, $blocked ) ) {
							$has_macro_or_external_content = true;
						}
					}
					$expanded_bytes += isset( $stat['size'] ) ? (int) $stat['size'] : 0;
					if ( $expanded_bytes > 20 * 1024 * 1024 ) {
						return new WP_Error( 'stockland_agent_office_package_expanded_size', 'The Office document expands beyond the 20 MB safe processing limit.', array( 'status' => 413 ) );
					}
					$names[ $name ] = true;
				}
				if ( $has_macro_or_external_content ) {
					return new WP_Error( 'stockland_agent_office_active_content', 'Office documents containing macros, embedded objects, scripts or external links are not accepted.', array( 'status' => 415 ) );
				}
				foreach ( $office_packages[ $extension ] as $required_entry ) {
					if ( ! isset( $names[ $required_entry ] ) ) {
						return new WP_Error( 'stockland_agent_office_structure', 'The Office document does not contain the expected document parts.', array( 'status' => 415 ) );
					}
				}
				if ( 'odt' === $extension ) {
					$mime_stream = $zip->getFromName( 'mimetype' );
					if ( 'application/vnd.oasis.opendocument.text' !== (string) $mime_stream ) {
						return new WP_Error( 'stockland_agent_office_mimetype', 'The OpenDocument file does not identify itself as a text document.', array( 'status' => 415 ) );
					}
				}
			} finally {
				$zip->close();
			}
			return true;
		}

		if ( in_array( $extension, array( 'doc', 'xls', 'ppt' ), true ) ) {
			$signature = file_get_contents( $path, false, null, 0, 8 );
			if ( "\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1" !== $signature ) {
				return new WP_Error( 'stockland_agent_legacy_office_signature', 'The legacy Office file signature is invalid.', array( 'status' => 415 ) );
			}
		}

		if ( in_array( $extension, array( 'png', 'jpg', 'jpeg', 'webp', 'gif' ), true ) ) {
			$image = function_exists( 'getimagesize' ) ? @getimagesize( $path ) : false;
			if ( ! is_array( $image ) || empty( $image[0] ) || empty( $image[1] ) || $image[0] > 10000 || $image[1] > 10000 || ( (int) $image[0] * (int) $image[1] ) > 40000000 ) {
				return new WP_Error( 'stockland_agent_image_dimensions', 'The image is invalid or exceeds the 40 megapixel processing limit.', array( 'status' => 413 ) );
			}
		}
		if ( 'pdf' === $extension ) {
			$signature = file_get_contents( $path, false, null, 0, 5 );
			if ( '%PDF-' !== $signature ) {
				return new WP_Error( 'stockland_agent_pdf_signature', 'The PDF file signature is invalid.', array( 'status' => 415 ) );
			}
		}
		return true;
	}

	private static function kind_for( $extension, $mime, $filename ) {
		if ( 0 === strpos( $mime, 'image/' ) ) { return 'image'; }
		if ( in_array( $extension, array( 'mp3', 'm4a', 'wav', 'ogg', 'flac' ), true ) || 0 === strpos( $mime, 'audio/' ) ) { return 'audio'; }
		if ( in_array( $extension, array( 'mp4', 'mov', 'webm' ), true ) && 0 !== strpos( $filename, 'video-frame-' ) ) { return 'video'; }
		if ( 0 === strpos( $filename, 'video-frame-' ) ) { return 'image'; }
		return 'file';
	}

	private static function frame_timestamp( $filename ) {
		if ( preg_match( '/video-frame-(\d{1,9})ms\./i', (string) $filename, $match ) ) { return absint( $match[1] ); }
		return null;
	}
}
