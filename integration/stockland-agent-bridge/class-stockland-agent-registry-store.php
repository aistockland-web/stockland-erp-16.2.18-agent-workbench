<?php
/**
 * Versioned, atomically replaceable Stockland operational-agent profile registry.
 *
 * Registry JSON configures optional specialist profiles only. It never defines
 * code, routes, arbitrary URLs, SQL, permissions, identities or provider secrets.
 * The generic assistant is independent of this registry and always remains
 * available through the ERP Gateway.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Stockland_Agent_Registry_Store {
	const SCHEMA_VERSION = '2.0.0';
	const REGISTRY_OPTION = 'stockland_agent_registry_v2';
	const HISTORY_OPTION = 'stockland_agent_registry_v2_history';
	const LOCK_OPTION = 'stockland_agent_registry_v2_lock';
	const MAX_PROFILES = 40;
	const MAX_REGISTRY_BYTES = 262144;
	const MAX_HISTORY = 15;
	const LOCK_SECONDS = 20;

	/**
	 * Baseline operational specialists. Each profile is restricted to an
	 * installed capability and the ERP's existing role checks. A1 actions only
	 * prepare proposals; they do not commit ERP transactions.
	 *
	 * @param array $known_capabilities Installed capability IDs.
	 * @return array
	 */
	private static function default_profiles( $known_capabilities = array() ) {
		$known = array_values( array_unique( array_map( 'sanitize_key', (array) $known_capabilities ) ) );
		$profiles = array(
			array(
				'id' => 'product-master',
				'version' => '1.0.0',
				'name' => 'Product Master Specialist',
				'purpose' => 'Find and explain existing Stockland SKU/Product Master records and prepare non-posting workflow briefs. It cannot create or import catalogue records.',
				'domain' => 'product_master',
				'roles' => array( 'owner', 'management', 'branch_manager', 'sales_employee', 'warehouse_employee', 'warehouse_manager', 'auditor' ),
				'capabilities' => array( 'stockland_product_search', 'stockland_agent_prepare_workflow_brief' , 'stockland_document_search' ),
				'action_tier' => 'A1',
				'enabled' => true,
				'instructions' => 'Use exact existing SKU search results. Never invent a SKU, size, colour, price or stock balance. Do not create, update, import or post Product Master records.',
			),
			array(
				'id' => 'warehouse-inventory',
				'version' => '1.0.0',
				'name' => 'Warehouse and Inventory Specialist',
				'purpose' => 'Assist with authorized SKU lookup and current location-scoped stock visibility. It does not execute transfers, adjustments, receiving or stock posting.',
				'domain' => 'inventory',
				'roles' => array( 'owner', 'management', 'branch_manager', 'warehouse_employee', 'warehouse_manager', 'auditor' ),
				'capabilities' => array( 'stockland_inventory_get_stock', 'stockland_product_search', 'stockland_agent_prepare_workflow_brief' , 'stockland_document_search' ),
				'action_tier' => 'A1',
				'enabled' => true,
				'instructions' => 'Use only authenticated ERP location scope. Do not infer User Warehouse balances from Central Warehouse or another branch. Never execute movement, adjustment, transfer or receiving actions.',
			),
			array(
				'id' => 'retail-pos',
				'version' => '1.0.0',
				'name' => 'Retail and POS Specialist',
				'purpose' => 'Review authorized daily POS import job status and prepare non-posting operational briefs. It cannot release or post a POS import.',
				'domain' => 'retail_pos',
				'roles' => array( 'owner', 'management', 'branch_manager', 'sales_employee', 'auditor' ),
				'capabilities' => array( 'stockland_pos_list_import_jobs', 'stockland_pos_get_import_job', 'stockland_agent_prepare_workflow_brief' , 'stockland_document_search' ),
				'action_tier' => 'A1',
				'enabled' => true,
				'instructions' => 'Daily POS import is upload, validation, staging, reconciliation, Branch Manager final release, then ERP posting. Never claim release or posting; only the existing Branch Manager workflow can authorize the final release.',
			),
			array(
				'id' => 'procurement-receiving',
				'version' => '1.0.0',
				'name' => 'Procurement and Receiving Specialist',
				'purpose' => 'Search authorized suppliers and purchase orders and prepare the existing ERP purchase-order proposals for the responsible role to confirm.',
				'domain' => 'procurement',
				'roles' => array( 'owner', 'management', 'warehouse_manager' ),
				'capabilities' => array( 'stockland_supplier_search', 'stockland_purchase_orders_list', 'stockland_purchase_order_get', 'stockland_purchase_order_prepare_create', 'stockland_purchase_order_prepare_submit', 'stockland_purchase_order_prepare_approve', 'stockland_purchase_order_prepare_receive' , 'stockland_document_search' ),
				'action_tier' => 'A1',
				'enabled' => true,
				'instructions' => 'Purchase-order capabilities create expiring proposals only. The responsible Management user submits, a different Owner approves, and the Warehouse Manager records physically accepted quantities through the ERP. Never claim a proposal is a committed transaction.',
			),
			array(
				'id' => 'management-intelligence',
				'version' => '1.0.0',
				'name' => 'Management Intelligence Specialist',
				'purpose' => 'Summarize authorized management dashboard information and prepare evidence-based, non-posting management briefs.',
				'domain' => 'management_intelligence',
				'roles' => array( 'owner', 'management', 'auditor' ),
				'capabilities' => array( 'stockland_management_dashboard', 'stockland_agent_prepare_workflow_brief' , 'stockland_document_search' ),
				'action_tier' => 'A1',
				'enabled' => true,
				'instructions' => 'Use only authorized dashboard data returned by Stockland. Never invent financial, tax, payroll, inventory or sales calculations. This specialist is read-only and non-posting.',
			),
		);
		if ( ! empty( $known ) ) {
			foreach ( $profiles as $index => $profile ) {
				$profiles[ $index ]['capabilities'] = array_values( array_intersect( $profile['capabilities'], $known ) );
			}
		}
		return array_values( array_filter( $profiles, static function ( $profile ) {
			return ! empty( $profile['capabilities'] );
		} ) );
	}

	/** Build the initial registry with only implemented, role-filtered specialists. */
	private static function empty_registry( $known_capabilities = array() ) {
		return array(
			'schema_version' => self::SCHEMA_VERSION,
			'registry_id' => 'stockland-operational-agents',
			'revision' => 0,
			'description' => 'Stockland baseline operational specialists, restricted to implemented ERP capabilities and existing role authorization. The generic assistant remains available independently.',
			'profiles' => self::default_profiles( $known_capabilities ),
		);
	}

	/** Load the stored registry or migrate existing user-created legacy overrides. */
	public static function get_registry( $known_capabilities = array() ) {
		$stored = get_option( self::REGISTRY_OPTION, null );
		if ( is_array( $stored ) && isset( $stored['schema_version'], $stored['profiles'] ) ) {
			return $stored;
		}
		if ( null !== $stored ) {
			return new WP_Error( 'stockland_agent_registry_corrupt', 'The stored operational-agent registry is invalid. Restore a previous Owner-reviewed registry revision.', array( 'status' => 500 ) );
		}

		$registry = self::empty_registry( $known_capabilities );
		$legacy = get_option( 'stockland_agent_definitions', array() );
		if ( is_array( $legacy ) ) {
			foreach ( $legacy as $id => $definition ) {
				if ( ! is_array( $definition ) || empty( $definition['id'] ) || sanitize_key( $definition['id'] ) !== sanitize_key( $id ) ) {
					continue;
				}
				$capabilities = isset( $definition['capabilities'] ) && is_array( $definition['capabilities'] )
					? array_values( array_intersect( array_map( 'sanitize_key', $definition['capabilities'] ), (array) $known_capabilities ) )
					: array();
				$roles = isset( $definition['roles'] ) && is_array( $definition['roles'] )
					? array_values( array_unique( array_map( 'sanitize_key', $definition['roles'] ) ) )
					: array();
				$registry['profiles'][] = array(
					'id' => sanitize_key( $id ),
					'version' => '1.0.0',
					'name' => sanitize_text_field( (string) ( $definition['name'] ?? $id ) ),
					'purpose' => sanitize_textarea_field( (string) ( $definition['purpose'] ?? 'Migrated legacy Stockland specialist.' ) ),
					'domain' => sanitize_key( (string) ( $definition['domain'] ?? 'general' ) ),
					'roles' => $roles,
					'capabilities' => $capabilities,
					'action_tier' => in_array( $definition['action_tier'] ?? 'A1', array( 'A0', 'A1' ), true ) ? $definition['action_tier'] : 'A1',
					'enabled' => ! empty( $definition['enabled'] ) && ! empty( $capabilities ),
					'instructions' => '',
				);
			}
		}
		if ( ! empty( $registry['profiles'] ) ) {
			$registry['revision'] = 1;
			$registry['description'] = 'Migrated Owner-created legacy profiles. Review and replace the complete profile set in the Agent Configuration Room.';
		}
		update_option( self::REGISTRY_OPTION, $registry, false );
		return $registry;
	}

	/** Remove server-owned audit metadata before validating an exported/imported registry document. */
	private static function configuration_payload( $input ) {
		if ( ! is_array( $input ) ) {
			return $input;
		}
		foreach ( array( 'updated_at_gmt', 'updated_by', 'rollback_from_revision' ) as $metadata ) {
			unset( $input[ $metadata ] );
		}
		return $input;
	}

	/** Validate and normalize a complete registry before dry-run or replacement. */
	public static function validate_registry( $input, $known_capabilities ) {
		if ( ! is_array( $input ) ) {
			return new WP_Error( 'stockland_agent_registry_invalid', 'The registry must be a JSON object.', array( 'status' => 400 ) );
		}
		$allowed_root = array( 'schema_version', 'registry_id', 'revision', 'description', 'profiles' );
		$unknown_root = array_diff( array_keys( $input ), $allowed_root );
		if ( ! empty( $unknown_root ) ) {
			return new WP_Error( 'stockland_agent_registry_unknown_fields', 'Unsupported registry fields: ' . implode( ', ', array_map( 'sanitize_key', $unknown_root ) ), array( 'status' => 400 ) );
		}
		if ( self::SCHEMA_VERSION !== (string) ( $input['schema_version'] ?? '' ) ) {
			return new WP_Error( 'stockland_agent_registry_schema_version', 'The registry must use schema version 2.0.0.', array( 'status' => 400 ) );
		}
		$registry_id = sanitize_key( (string) ( $input['registry_id'] ?? '' ) );
		if ( ! preg_match( '/^[a-z0-9][a-z0-9._-]{1,63}$/', $registry_id ) ) {
			return new WP_Error( 'stockland_agent_registry_id_invalid', 'The registry ID is invalid.', array( 'status' => 400 ) );
		}
		if ( ! isset( $input['profiles'] ) || ! is_array( $input['profiles'] ) || count( $input['profiles'] ) > self::MAX_PROFILES ) {
			return new WP_Error( 'stockland_agent_registry_profiles_invalid', 'The registry must contain an array of no more than ' . self::MAX_PROFILES . ' specialist profiles.', array( 'status' => 400 ) );
		}

		$known_capabilities = array_values( array_unique( array_map( 'sanitize_key', (array) $known_capabilities ) ) );
		$allowed_roles = array( 'owner', 'management', 'branch_manager', 'sales_employee', 'warehouse_employee', 'warehouse_manager', 'auditor' );
		$allowed_profile_fields = array(
			'id', 'version', 'name', 'purpose', 'domain', 'roles', 'capabilities',
			'action_tier', 'enabled', 'instructions', 'language_preferences', 'modality_preferences',
		);
		$seen = array();
		$profiles = array();
		foreach ( $input['profiles'] as $index => $profile ) {
			if ( ! is_array( $profile ) ) {
				return new WP_Error( 'stockland_agent_profile_invalid', 'Profile ' . ( $index + 1 ) . ' must be a JSON object.', array( 'status' => 400 ) );
			}
			$unknown = array_diff( array_keys( $profile ), $allowed_profile_fields );
			if ( ! empty( $unknown ) ) {
				return new WP_Error( 'stockland_agent_profile_unknown_fields', 'Profile ' . ( $index + 1 ) . ' contains unsupported fields: ' . implode( ', ', array_map( 'sanitize_key', $unknown ) ), array( 'status' => 400 ) );
			}

			$id = sanitize_key( (string) ( $profile['id'] ?? '' ) );
			$version = sanitize_text_field( (string) ( $profile['version'] ?? '' ) );
			$name = sanitize_text_field( (string) ( $profile['name'] ?? '' ) );
			$purpose = sanitize_textarea_field( (string) ( $profile['purpose'] ?? '' ) );
			$domain = sanitize_key( (string) ( $profile['domain'] ?? '' ) );
			$tier = strtoupper( sanitize_text_field( (string) ( $profile['action_tier'] ?? 'A1' ) ) );
			if ( ! preg_match( '/^[a-z0-9][a-z0-9_-]{1,47}$/', $id ) || isset( $seen[ $id ] ) ) {
				return new WP_Error( 'stockland_agent_profile_id_invalid', 'Profile ' . ( $index + 1 ) . ' has an invalid or duplicate ID.', array( 'status' => 400 ) );
			}
			if ( ! preg_match( '/^[0-9]+\.[0-9]+\.[0-9]+$/', $version ) ) {
				return new WP_Error( 'stockland_agent_profile_version_invalid', 'Profile ' . $id . ' must have a semantic version such as 1.0.0.', array( 'status' => 400 ) );
			}
			if ( '' === $name || strlen( $name ) > 80 || '' === $purpose || strlen( $purpose ) > 1200 || '' === $domain || ! in_array( $tier, array( 'A0', 'A1' ), true ) ) {
				return new WP_Error( 'stockland_agent_profile_fields_invalid', 'Profile ' . $id . ' needs a name, purpose, domain and a supported A0/A1 action tier.', array( 'status' => 400 ) );
			}
			$roles = isset( $profile['roles'] ) && is_array( $profile['roles'] )
				? array_values( array_unique( array_map( 'sanitize_key', $profile['roles'] ) ) )
				: array();
			if ( empty( $roles ) || array_diff( $roles, $allowed_roles ) ) {
				return new WP_Error( 'stockland_agent_profile_roles_invalid', 'Profile ' . $id . ' must use only current Stockland role IDs.', array( 'status' => 400 ) );
			}
			$capabilities = isset( $profile['capabilities'] ) && is_array( $profile['capabilities'] )
				? array_values( array_unique( array_map( 'sanitize_key', $profile['capabilities'] ) ) )
				: array();
			$unknown_capabilities = array_diff( $capabilities, $known_capabilities );
			if ( empty( $capabilities ) || ! empty( $unknown_capabilities ) ) {
				return new WP_Error( 'stockland_agent_profile_capabilities_invalid', 'Profile ' . $id . ' references missing or unregistered ERP capabilities: ' . implode( ', ', $unknown_capabilities ), array( 'status' => 400 ) );
			}
			$instructions = isset( $profile['instructions'] ) ? sanitize_textarea_field( (string) $profile['instructions'] ) : '';
			if ( strlen( $instructions ) > 8000 ) {
				return new WP_Error( 'stockland_agent_profile_instructions_too_long', 'Profile ' . $id . ' instructions exceed 8,000 characters.', array( 'status' => 400 ) );
			}
			if ( preg_match( '/(?:sk-[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)/i', $instructions ) ) {
				return new WP_Error( 'stockland_agent_profile_secret_rejected', 'Profile ' . $id . ' appears to contain a credential or private key; secrets belong in server configuration.', array( 'status' => 400 ) );
			}

			if ( ! array_key_exists( 'enabled', $profile ) || ! is_bool( $profile['enabled'] ) ) {
				return new WP_Error( 'stockland_agent_profile_enabled_invalid', 'Profile ' . $id . ' enabled must be an explicit JSON boolean.', array( 'status' => 400 ) );
			}
			$profile_normalized = array(
				'id' => $id,
				'version' => $version,
				'name' => $name,
				'purpose' => $purpose,
				'domain' => $domain,
				'roles' => $roles,
				'capabilities' => $capabilities,
				'action_tier' => $tier,
				'enabled' => $profile['enabled'],
				'instructions' => $instructions,
			);
			if ( isset( $profile['language_preferences'] ) && is_array( $profile['language_preferences'] ) ) {
				$profile_normalized['language_preferences'] = array_values( array_unique( array_filter( array_map( 'sanitize_text_field', $profile['language_preferences'] ) ) ) );
			}
			if ( isset( $profile['modality_preferences'] ) ) {
				if ( ! is_array( $profile['modality_preferences'] ) ) {
					return new WP_Error( 'stockland_agent_profile_modality_invalid', 'Profile ' . $id . ' modality_preferences must be a JSON object.', array( 'status' => 400 ) );
				}
				$allowed_modalities = array( 'image', 'documents', 'spreadsheets', 'audio', 'live_voice', 'video' );
				$unknown_modalities = array_diff( array_keys( $profile['modality_preferences'] ), $allowed_modalities );
				if ( ! empty( $unknown_modalities ) ) {
					return new WP_Error( 'stockland_agent_profile_modality_unknown', 'Profile ' . $id . ' contains unsupported modality preferences.', array( 'status' => 400 ) );
				}
				$modalities = array();
				foreach ( $allowed_modalities as $modality ) {
					if ( array_key_exists( $modality, $profile['modality_preferences'] ) ) {
						if ( ! is_bool( $profile['modality_preferences'][ $modality ] ) ) {
							return new WP_Error( 'stockland_agent_profile_modality_invalid', 'Profile ' . $id . ' modality preferences must be boolean values.', array( 'status' => 400 ) );
						}
						$modalities[ $modality ] = $profile['modality_preferences'][ $modality ];
					}
				}
				$profile_normalized['modality_preferences'] = $modalities;
			}
			$profiles[] = $profile_normalized;
			$seen[ $id ] = true;
		}

		$description = isset( $input['description'] ) ? sanitize_textarea_field( (string) $input['description'] ) : '';
		$result = array(
			'schema_version' => self::SCHEMA_VERSION,
			'registry_id' => $registry_id,
			'revision' => max( 0, absint( $input['revision'] ?? 0 ) ),
			'description' => $description,
			'profiles' => $profiles,
		);
		if ( strlen( wp_json_encode( $result ) ) > self::MAX_REGISTRY_BYTES ) {
			return new WP_Error( 'stockland_agent_registry_too_large', 'The complete registry exceeds 256 KB.', array( 'status' => 413 ) );
		}
		return $result;
	}

	/** Compare complete registry profiles for Owner preview. */
	public static function diff( $current, $next ) {
		$current_map = array();
		$next_map = array();
		foreach ( (array) ( $current['profiles'] ?? array() ) as $profile ) {
			$current_map[ $profile['id'] ] = $profile;
		}
		foreach ( (array) ( $next['profiles'] ?? array() ) as $profile ) {
			$next_map[ $profile['id'] ] = $profile;
		}
		$added = array_values( array_diff( array_keys( $next_map ), array_keys( $current_map ) ) );
		$removed = array_values( array_diff( array_keys( $current_map ), array_keys( $next_map ) ) );
		$updated = array();
		$unchanged = array();
		foreach ( array_intersect( array_keys( $current_map ), array_keys( $next_map ) ) as $id ) {
			$old = $current_map[ $id ];
			$new = $next_map[ $id ];
			unset( $old['version'], $new['version'] );
			$old_json = wp_json_encode( $old );
			$new_json = wp_json_encode( $new );
			if ( hash_equals( hash( 'sha256', $old_json ), hash( 'sha256', $new_json ) ) ) {
				$unchanged[] = $id;
			} else {
				$updated[] = $id;
			}
		}
		return array(
			'added' => $added,
			'updated' => $updated,
			'removed' => $removed,
			'unchanged' => $unchanged,
			'counts' => array( 'added' => count( $added ), 'updated' => count( $updated ), 'removed' => count( $removed ), 'unchanged' => count( $unchanged ) ),
		);
	}

	/** Read current revision; migrate once from explicitly saved legacy overrides. */
	public static function load( $known_capabilities = array() ) {
		$registry = get_option( self::REGISTRY_OPTION, null );
		if ( is_array( $registry ) ) {
			if ( self::SCHEMA_VERSION !== ( $registry['schema_version'] ?? '' ) || ! isset( $registry['profiles'] ) || ! is_array( $registry['profiles'] ) ) {
				return new WP_Error( 'stockland_agent_registry_corrupt', 'The stored agent registry is invalid. Use the Owner rollback function to restore a valid revision.', array( 'status' => 500 ) );
			}
			$validated = self::validate_registry( self::configuration_payload( $registry ), $known_capabilities );
			if ( is_wp_error( $validated ) ) {
				return new WP_Error(
					'stockland_agent_registry_corrupt',
					'The stored agent registry no longer matches installed Stockland roles/capabilities. Restore an Owner-reviewed compatible revision.',
					array( 'status' => 500, 'validation_code' => $validated->get_error_code() )
				);
			}
			$validated['revision'] = absint( $registry['revision'] ?? 0 );
			foreach ( array( 'updated_at_gmt', 'updated_by', 'rollback_from_revision' ) as $metadata ) {
				if ( isset( $registry[ $metadata ] ) ) {
					$validated[ $metadata ] = $registry[ $metadata ];
				}
			}

			// Upgrade only the untouched, automatically seeded default registry.
			// An Owner-saved registry has revision > 0 and is never rewritten here.
			if ( 0 === (int) $validated['revision'] && empty( $registry['updated_by'] ) ) {
				$default_profiles = self::default_profiles( $known_capabilities );
				$default_pos = false;
				foreach ( $default_profiles as $default_profile ) {
					if ( 'retail-pos' === (string) ( $default_profile['id'] ?? '' ) ) {
						$default_pos = $default_profile;
						break;
					}
				}
				if ( is_array( $default_pos ) ) {
					foreach ( $validated['profiles'] as $profile_index => $profile ) {
						if ( 'retail-pos' !== (string) ( $profile['id'] ?? '' ) ) {
							continue;
						}
						$expected_old_roles = array_values( array_diff( $default_pos['roles'], array( 'sales_employee' ) ) );
						$profile_keys = array_keys( $profile );
						$default_keys = array_keys( $default_pos );
						sort( $profile_keys );
						sort( $default_keys );
						$matches_default = $profile_keys === $default_keys && $expected_old_roles === (array) ( $profile['roles'] ?? array() );
						foreach ( array( 'version', 'name', 'purpose', 'domain', 'capabilities', 'action_tier', 'enabled', 'instructions' ) as $field ) {
							if ( ( $profile[ $field ] ?? null ) !== ( $default_pos[ $field ] ?? null ) ) {
								$matches_default = false;
								break;
							}
						}
						if ( $matches_default ) {
							$validated['profiles'][ $profile_index ]['roles'] = $default_pos['roles'];
							update_option( self::REGISTRY_OPTION, $validated, false );
						}
						break;
					}
				}
			}
			return $validated;
		}
		if ( null !== $registry ) {
			return new WP_Error( 'stockland_agent_registry_corrupt', 'The stored agent registry is invalid.', array( 'status' => 500 ) );
		}

		$legacy = get_option( 'stockland_agent_definitions', array() );
		$migrated_profiles = array();
		if ( is_array( $legacy ) ) {
			foreach ( $legacy as $id => $profile ) {
				if ( ! is_array( $profile ) || empty( $profile['id'] ) || sanitize_key( $profile['id'] ) !== sanitize_key( $id ) ) {
					continue;
				}
				$capabilities = array_values( array_intersect( array_map( 'sanitize_key', (array) ( $profile['capabilities'] ?? array() ) ), (array) $known_capabilities ) );
				$migrated_profiles[] = array(
					'id' => sanitize_key( $profile['id'] ),
					'version' => '1.0.0',
					'name' => sanitize_text_field( (string) ( $profile['name'] ?? $id ) ),
					'purpose' => sanitize_textarea_field( (string) ( $profile['purpose'] ?? 'Migrated saved Stockland specialist.' ) ),
					'domain' => sanitize_key( (string) ( $profile['domain'] ?? 'general' ) ),
					'roles' => array_values( array_intersect( array_map( 'sanitize_key', (array) ( $profile['roles'] ?? array() ) ), array( 'owner', 'management', 'branch_manager', 'sales_employee', 'warehouse_employee', 'warehouse_manager', 'auditor' ) ) ),
					'capabilities' => $capabilities,
					'action_tier' => in_array( $profile['action_tier'] ?? 'A1', array( 'A0', 'A1' ), true ) ? $profile['action_tier'] : 'A1',
					'enabled' => ! empty( $profile['enabled'] ) && ! empty( $capabilities ),
					'instructions' => '',
				);
			}
		}

		$profiles = ! empty( $migrated_profiles ) ? $migrated_profiles : self::default_profiles( $known_capabilities );
		$registry = array(
			'schema_version' => self::SCHEMA_VERSION,
			'registry_id' => 'stockland-operational-agents',
			'revision' => empty( $migrated_profiles ) ? 0 : 1,
			'description' => ! empty( $migrated_profiles ) ? 'Migrated saved legacy profiles. Owner can now replace the complete set as one JSON registry.' : 'Stockland baseline operational specialists restricted to implemented, role-checked ERP capabilities.',
			'profiles' => $profiles,
		);
		update_option( self::REGISTRY_OPTION, $registry, false );
		return $registry;
	}

	/** Acquire an atomic options-table lock so simultaneous Owner imports cannot race. */
	private static function acquire_lock() {
		global $wpdb;
		$token = wp_generate_uuid4();
		$now = time();
		$value = $token . '|' . ( $now + self::LOCK_SECONDS );
		if ( add_option( self::LOCK_OPTION, $value, '', false ) ) {
			return $value;
		}
		$existing = (string) get_option( self::LOCK_OPTION, '' );
		$parts = explode( '|', $existing );
		$expires = isset( $parts[1] ) ? absint( $parts[1] ) : 0;
		if ( $expires > 0 && $expires <= $now ) {
			$wpdb->delete( $wpdb->options, array( 'option_name' => self::LOCK_OPTION, 'option_value' => $existing ), array( '%s', '%s' ) );
			wp_cache_delete( self::LOCK_OPTION, 'options' );
			if ( add_option( self::LOCK_OPTION, $value, '', false ) ) {
				return $value;
			}
		}
		return false;
	}

	private static function release_lock( $value ) {
		global $wpdb;
		$wpdb->delete( $wpdb->options, array( 'option_name' => self::LOCK_OPTION, 'option_value' => $value ), array( '%s', '%s' ) );
		wp_cache_delete( self::LOCK_OPTION, 'options' );
	}

	private static function remember_revision( $registry, $user_id ) {
		$history = get_option( self::HISTORY_OPTION, array() );
		if ( ! is_array( $history ) ) {
			$history = array();
		}
		$json = wp_json_encode( $registry );
		$history[] = array(
			'revision' => (int) ( $registry['revision'] ?? 0 ),
			'updated_at_gmt' => current_time( 'mysql', true ),
			'updated_by' => absint( $user_id ),
			'sha256' => hash( 'sha256', $json ),
			'registry' => $registry,
		);
		update_option( self::HISTORY_OPTION, array_slice( $history, -self::MAX_HISTORY ), false );
	}

	/** Preview a complete replacement without writing it. */
	public static function preview( $input, $expected_revision, $known_capabilities ) {
		$current = self::load( $known_capabilities );
		if ( is_wp_error( $current ) ) {
			return $current;
		}
		if ( (int) $expected_revision !== (int) $current['revision'] ) {
			return new WP_Error( 'stockland_agent_registry_revision_conflict', 'The registry changed after it was exported. Refresh it and re-apply your edits to the latest revision.', array( 'status' => 409 ) );
		}
		$normalized = self::validate_registry( self::configuration_payload( $input ), $known_capabilities );
		if ( is_wp_error( $normalized ) ) {
			return $normalized;
		}
		$normalized['revision'] = (int) $current['revision'];
		return array( 'registry' => $normalized, 'diff' => self::diff( $current, $normalized ), 'current_revision' => (int) $current['revision'] );
	}

	/** Replace all profiles atomically with expected-revision protection and an audit snapshot. */
	public static function replace( $input, $expected_revision, $known_capabilities, $user_id ) {
		$lock = self::acquire_lock();
		if ( ! $lock ) {
			return new WP_Error( 'stockland_agent_registry_busy', 'Another Owner registry update is in progress. Refresh and retry after it finishes.', array( 'status' => 409 ) );
		}
		try {
			$current = self::load( $known_capabilities );
			if ( is_wp_error( $current ) ) {
				return $current;
			}
			if ( (int) $expected_revision !== (int) $current['revision'] ) {
				return new WP_Error( 'stockland_agent_registry_revision_conflict', 'The registry changed before replacement. Refresh and preview again.', array( 'status' => 409 ) );
			}
			$next = self::validate_registry( self::configuration_payload( $input ), $known_capabilities );
			if ( is_wp_error( $next ) ) {
				return $next;
			}
			$diff = self::diff( $current, $next );
			if ( wp_json_encode( $current ) === wp_json_encode( $next ) ) {
				return array( 'registry' => $current, 'diff' => $diff, 'unchanged' => true );
			}
			self::remember_revision( $current, $user_id );
			$next['revision'] = (int) $current['revision'] + 1;
			$next['updated_at_gmt'] = current_time( 'mysql', true );
			$next['updated_by'] = absint( $user_id );
			update_option( self::REGISTRY_OPTION, $next, false );
			$stored = get_option( self::REGISTRY_OPTION, array() );
			if ( ! is_array( $stored ) || (int) ( $stored['revision'] ?? -1 ) !== (int) $next['revision'] ) {
				return new WP_Error( 'stockland_agent_registry_save_failed', 'The new registry revision could not be verified after saving.', array( 'status' => 500 ) );
			}
			return array( 'registry' => $stored, 'diff' => $diff, 'unchanged' => false );
		} finally {
			self::release_lock( $lock );
		}
	}

	/** Roll back to a previously recorded complete registry as a new revision. */
	public static function rollback( $target_revision, $expected_revision, $known_capabilities, $user_id ) {
		$lock = self::acquire_lock();
		if ( ! $lock ) {
			return new WP_Error( 'stockland_agent_registry_busy', 'Another Owner registry update is in progress.', array( 'status' => 409 ) );
		}
		try {
			$current = self::load( $known_capabilities );
			if ( is_wp_error( $current ) ) {
				return $current;
			}
			if ( (int) $expected_revision !== (int) $current['revision'] ) {
				return new WP_Error( 'stockland_agent_registry_revision_conflict', 'The registry changed before rollback. Refresh the registry history.', array( 'status' => 409 ) );
			}
			$history = get_option( self::HISTORY_OPTION, array() );
			$target = false;
			foreach ( array_reverse( is_array( $history ) ? $history : array() ) as $item ) {
				if ( (int) ( $item['revision'] ?? -1 ) === (int) $target_revision && is_array( $item['registry'] ?? null ) ) {
					$target = $item['registry'];
					break;
				}
			}
			if ( ! is_array( $target ) ) {
				return new WP_Error( 'stockland_agent_registry_history_not_found', 'The requested registry revision is not available in the saved rollback history.', array( 'status' => 404 ) );
			}
			$normalized = self::validate_registry( self::configuration_payload( $target ), $known_capabilities );
			if ( is_wp_error( $normalized ) ) {
				return $normalized;
			}
			self::remember_revision( $current, $user_id );
			$normalized['revision'] = (int) $current['revision'] + 1;
			$normalized['updated_at_gmt'] = current_time( 'mysql', true );
			$normalized['updated_by'] = absint( $user_id );
			$normalized['rollback_from_revision'] = (int) $target_revision;
			update_option( self::REGISTRY_OPTION, $normalized, false );
			$stored = get_option( self::REGISTRY_OPTION, array() );
			if ( ! is_array( $stored ) || (int) ( $stored['revision'] ?? -1 ) !== (int) $normalized['revision'] ) {
				return new WP_Error( 'stockland_agent_registry_rollback_failed', 'Registry rollback could not be verified.', array( 'status' => 500 ) );
			}
			return array( 'registry' => $stored, 'restored_revision' => (int) $target_revision );
		} finally {
			self::release_lock( $lock );
		}
	}

	/** Return revision metadata only; profile JSON is fetched separately for export. */
	public static function history() {
		$history = get_option( self::HISTORY_OPTION, array() );
		$items = array();
		foreach ( is_array( $history ) ? array_reverse( $history ) : array() as $item ) {
			$items[] = array(
				'revision' => (int) ( $item['revision'] ?? 0 ),
				'updated_at_gmt' => (string) ( $item['updated_at_gmt'] ?? '' ),
				'updated_by' => (int) ( $item['updated_by'] ?? 0 ),
				'sha256' => (string) ( $item['sha256'] ?? '' ),
			);
		}
		return $items;
	}
}
