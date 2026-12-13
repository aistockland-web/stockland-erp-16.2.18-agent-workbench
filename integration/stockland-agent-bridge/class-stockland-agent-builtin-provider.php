<?php
/**
 * Built-in Stockland agent engine.
 *
 * Runs entirely inside the ERP: no outside router, API, key or network call. It reads the
 * user's request, picks the matching read-only ERP capability from the tools the signed-in
 * user and this specialist are already allowed to use, calls it through the gateway (so ERP
 * roles, branch scope, rate limits and audit all apply) and answers from the ERP's own data.
 *
 * It is a rule-based engine, not a language model. An optional external provider route can
 * replace it per specialist at any time from the Agent Configuration Room.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

class Stockland_Agent_Builtin_Provider implements Stockland_Agent_Provider_Interface {
	const ADAPTER_ID = 'stockland_builtin';

	/** @var object Gateway exposing invoke_capability(). */
	private $gateway;

	public function __construct( $gateway ) {
		$this->gateway = $gateway;
	}

	public function capabilities() {
		return array(
			'text_input' => true,
			'text_output' => true,
			'streaming' => false,
			'function_calling' => true,
			'structured_outputs' => false,
			'image_input' => false,
			'document_input' => false,
			'spreadsheet_input' => false,
			'audio_file_transcription' => false,
			'realtime_audio_input' => false,
			'speech_output' => false,
			'audio_interruption' => false,
			'video_file_pipeline' => false,
			'native_video_input' => false,
			'live_camera_frames' => false,
		);
	}

	public function create_realtime_session( $tools, $instructions, $offer_sdp = '' ) {
		return new WP_Error( 'stockland_agent_voice_unavailable', 'Live voice needs the optional multimodal provider. The built-in engine answers text.', array( 'status' => 503 ) );
	}

	public function run( $history, $tools, $instructions, $attachments = array() ) {
		$message = $this->last_user_message( $history );
		$available = array();
		foreach ( (array) $tools as $tool ) {
			if ( is_array( $tool ) && isset( $tool['name'] ) ) {
				$available[ (string) $tool['name'] ] = $tool;
			}
		}
		$prefix = '';
		if ( ! empty( $attachments ) ) {
			$prefix = "Files, camera, audio and video are read only when the optional multimodal provider is connected. Answering from your text.\n\n";
		}
		if ( '' === trim( $message ) ) {
			return array( 'text' => $prefix . $this->help_text( $available ), 'tool_events' => array() );
		}

		if ( preg_match( '/^\s*(hi|hello|hey|help|what can you do|\?)\W*$/i', $message ) ) {
			return array( 'text' => $prefix . $this->help_text( $available ), 'tool_events' => array() );
		}
		$plan = $this->plan( $message, $available );
		if ( empty( $plan ) ) {
			return array( 'text' => $prefix . $this->help_text( $available ), 'tool_events' => array() );
		}

		$events = array();
		$sections = array();
		foreach ( $plan as $step ) {
			$name = $step['name'];
			$args = $this->complete_arguments( $available[ $name ], $step['args'] );
			$result = $this->gateway->invoke_capability( $name, $args );
			$ok = is_array( $result ) && ! empty( $result['ok'] );
			$events[] = array( 'name' => $name, 'status' => $ok ? 'success' : 'rejected' );
			$sections[] = $this->render( $step['title'], $result );
		}
		return array( 'text' => $prefix . implode( "\n\n", $sections ), 'tool_events' => $events );
	}

	private function last_user_message( $history ) {
		for ( $i = count( (array) $history ) - 1; $i >= 0; $i-- ) {
			$item = $history[ $i ];
			if ( is_array( $item ) && 'user' === ( $item['role'] ?? '' ) ) {
				return (string) ( $item['content'] ?? '' );
			}
		}
		return '';
	}

	/** Choose read-only capabilities that match the request and that this specialist may use. */
	private function plan( $message, $available ) {
		$text = strtolower( $message );
		$plan = array();
		$has = static function ( $names ) use ( $available ) {
			return isset( $available[ $names ] );
		};
		$sku = $this->extract_sku( $message );
		$query = $this->query_terms( $message );

		if ( $has( 'stockland_inventory_get_stock' ) && '' !== $sku && preg_match( '/\b(stock|available|availability|how many|on hand|quantity|qty|balance)\b/', $text ) ) {
			$plan[] = array( 'name' => 'stockland_inventory_get_stock', 'title' => 'Stock for ' . $sku, 'args' => array( 'sku' => $sku, 'location_id' => null ) );
		}
		if ( $has( 'stockland_product_search' ) && empty( $plan ) && preg_match( '/\b(find|search|look ?up|product|sku|barcode|price|item|show|color|colour|size|brand)\b/', $text ) ) {
			$plan[] = array( 'name' => 'stockland_product_search', 'title' => 'Products matching "' . $query . '"', 'args' => array( 'q' => '' !== $sku ? $sku : $query, 'limit' => 8 ) );
		}
		if ( $has( 'stockland_pos_list_import_jobs' ) && preg_match( '/\b(pos|daily sales|import|imports|upload|release)\b/', $text ) ) {
			$plan[] = array( 'name' => 'stockland_pos_list_import_jobs', 'title' => 'Daily POS import jobs', 'args' => array() );
		}
		if ( $has( 'stockland_management_dashboard' ) && preg_match( '/\b(dashboard|overview|summary|kpi|performance|sales|management|status|today)\b/', $text ) ) {
			$plan[] = array( 'name' => 'stockland_management_dashboard', 'title' => 'Management dashboard', 'args' => array() );
		}
		if ( $has( 'stockland_supplier_search' ) && preg_match( '/\b(supplier|vendor)s?\b/', $text ) ) {
			$supplier_query = trim( preg_replace( '/\b(suppliers?|vendors?)\b/i', '', $query ) );
			$plan[] = array( 'name' => 'stockland_supplier_search', 'title' => 'Suppliers', 'args' => array( 'q' => $supplier_query ) );
		}
		if ( $has( 'stockland_purchase_orders_list' ) && preg_match( '/\b(purchase orders?|po|pos pending|orders?|receiving|receive)\b/', $text ) && ! preg_match( '/\b(pos import|daily pos)\b/', $text ) ) {
			$status = null;
			foreach ( array( 'draft', 'submitted', 'approved', 'received', 'cancelled' ) as $word ) {
				if ( false !== strpos( $text, $word ) ) { $status = strtoupper( $word ); break; }
			}
			$plan[] = array( 'name' => 'stockland_purchase_orders_list', 'title' => 'Purchase orders', 'args' => array( 'status' => $status ) );
		}
		if ( $has( 'stockland_document_search' ) && ( empty( $plan ) || preg_match( '/\b(document|policy|procedure|sop|manual|file|how do i|guide)\b/', $text ) ) ) {
			$plan[] = array( 'name' => 'stockland_document_search', 'title' => 'Your documents', 'args' => array( 'query' => $query, 'limit' => 8 ) );
		}
		return array_slice( $plan, 0, 3 );
	}

	private function extract_sku( $message ) {
		if ( preg_match_all( '/\b[A-Za-z0-9]{2,}(?:[-_.][A-Za-z0-9]+)+\b|\b\d{6,14}\b/', $message, $m ) && ! empty( $m[0] ) ) {
			return substr( (string) $m[0][0], 0, 64 );
		}
		return '';
	}

	private function query_terms( $message ) {
		$stop = '/\b(please|can|you|could|show|me|find|search|for|the|a|an|of|in|is|are|what|whats|which|do|we|have|get|give|look|up|about|my|stock|available|how|many|price|product|products|sku|item|items)\b/i';
		$clean = trim( preg_replace( '/\s+/', ' ', preg_replace( $stop, ' ', preg_replace( '/[^\p{L}\p{N}\s\-_.]/u', ' ', $message ) ) ) );
		return substr( '' !== $clean ? $clean : trim( $message ), 0, 100 );
	}

	/** Supply every property the strict tool schema requires so the gateway accepts the call. */
	private function complete_arguments( $tool, $given ) {
		$schema = isset( $tool['parameters'] ) && is_array( $tool['parameters'] ) ? $tool['parameters'] : array();
		$props = isset( $schema['properties'] ) ? (array) $schema['properties'] : array();
		$args = array();
		foreach ( $props as $key => $def ) {
			$def = (array) $def;
			if ( array_key_exists( $key, $given ) ) { $args[ $key ] = $given[ $key ]; continue; }
			$type = $def['type'] ?? 'string';
			$types = (array) $type;
			if ( in_array( 'null', $types, true ) ) { $args[ $key ] = null; }
			elseif ( in_array( 'integer', $types, true ) ) { $args[ $key ] = isset( $def['minimum'] ) ? (int) $def['minimum'] : 1; }
			elseif ( in_array( 'array', $types, true ) ) { $args[ $key ] = array(); }
			else { $args[ $key ] = ''; }
		}
		return $args;
	}

	private function render( $title, $result ) {
		if ( ! is_array( $result ) || empty( $result['ok'] ) ) {
			$why = is_array( $result ) && ! empty( $result['error'] ) ? str_replace( '_', ' ', (string) $result['error'] ) : 'not available';
			return $title . ': the ERP did not return data (' . $why . '). Nothing was changed.';
		}
		$records = $this->find_records( $result );
		if ( ! empty( $records ) ) {
			$lines = array();
			foreach ( array_slice( $records, 0, 8 ) as $record ) {
				$lines[] = '• ' . $this->describe( $record );
			}
			$more = count( $records ) > 8 ? "\n…and " . ( count( $records ) - 8 ) . ' more.' : '';
			return $title . ' (' . count( $records ) . "):\n" . implode( "\n", $lines ) . $more;
		}
		$scalars = $this->describe( $result, 12 );
		return $title . ":\n" . ( '' !== $scalars ? $scalars : 'No matching records.' );
	}

	private function find_records( $data, $depth = 0 ) {
		if ( ! is_array( $data ) || $depth > 3 ) { return array(); }
		if ( ! empty( $data ) && array_keys( $data ) === range( 0, count( $data ) - 1 ) && is_array( $data[0] ) ) { return $data; }
		foreach ( $data as $value ) {
			$found = $this->find_records( $value, $depth + 1 );
			if ( ! empty( $found ) ) { return $found; }
		}
		return array();
	}

	private function describe( $record, $limit = 6 ) {
		$parts = array();
		foreach ( (array) $record as $key => $value ) {
			if ( in_array( $key, array( 'ok', 'request_id', 'status_code' ), true ) ) { continue; }
			if ( is_scalar( $value ) && '' !== (string) $value ) {
				$parts[] = str_replace( '_', ' ', (string) $key ) . ': ' . ( is_bool( $value ) ? ( $value ? 'yes' : 'no' ) : (string) $value );
			} elseif ( is_array( $value ) && ! empty( $value ) && 0 === $limit % 12 ) {
				$inner = array();
				foreach ( $value as $k => $v ) {
					if ( is_scalar( $v ) && '' !== (string) $v ) { $inner[] = str_replace( '_', ' ', (string) $k ) . ' ' . (string) $v; }
					if ( count( $inner ) >= 6 ) { break; }
				}
				if ( $inner ) { $parts[] = str_replace( '_', ' ', (string) $key ) . ': ' . implode( ', ', $inner ); }
			}
			if ( count( $parts ) >= $limit ) { break; }
		}
		return implode( ' · ', $parts );
	}

	private function help_text( $available ) {
		$labels = array(
			'stockland_product_search' => 'find products by SKU, name, brand, colour, size or barcode',
			'stockland_inventory_get_stock' => 'check stock for a SKU (for example "stock for ABC-123")',
			'stockland_pos_list_import_jobs' => 'show Daily POS import jobs',
			'stockland_management_dashboard' => 'show the management dashboard summary',
			'stockland_supplier_search' => 'search suppliers',
			'stockland_purchase_orders_list' => 'list purchase orders (draft, submitted, approved, received)',
			'stockland_document_search' => 'search your uploaded documents',
		);
		$can = array();
		foreach ( $labels as $name => $label ) {
			if ( isset( $available[ $name ] ) ) { $can[] = '• ' . $label; }
		}
		if ( empty( $can ) ) {
			return 'No ERP lookups are assigned to this assistant for your role. Ask the Owner to review it in the Agent Configuration Room.';
		}
		return "I run inside your ERP and answer from its live records. I can:\n" . implode( "\n", $can ) . "\n\nTo create or change records, use the ERP screens; I only read and prepare briefs.";
	}
}
