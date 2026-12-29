<?php
/**
 * Build integrated plugin ZIP without modifying the uploaded source package.
 * Usage: php scripts/build/apply-agent-bridge.php --installer="..." --output=build/output
 */
$root = dirname( __DIR__, 2 );
$config = json_decode( file_get_contents( $root . '/config/source-package.json' ), true );
$options = getopt( '', array( 'installer:', 'output:' ) );
$installer = isset( $options['installer'] ) ? $options['installer'] : $root . '/' . $config['repository_path'];
$output_dir = isset( $options['output'] ) ? $options['output'] : $root . '/build/output';
if ( ! is_file( $installer ) ) { fwrite( STDERR, "Installer ZIP not found.\n" ); exit( 2 ); }
if ( ! class_exists( 'ZipArchive' ) ) { fwrite( STDERR, "PHP ZipArchive extension required.\n" ); exit( 2 ); }
$actual_hash = hash_file( 'sha256', $installer );
if ( ! hash_equals( strtolower( $config['expected_sha256'] ), strtolower( $actual_hash ) ) ) {
	fwrite( STDERR, "Installer SHA-256 mismatch; refusing overlay.\n" ); exit( 3 );
}
$work = $root . '/build/source-extracted';
if ( is_dir( $work ) ) { remove_tree( $work ); }
if ( ! mkdir( $work, 0775, true ) ) { fwrite( STDERR, "Cannot create extraction folder.\n" ); exit( 2 ); }
$zip = new ZipArchive();
if ( true !== $zip->open( $installer ) || ! $zip->extractTo( $work ) ) { fwrite( STDERR, "ZIP extraction failed.\n" ); exit( 3 ); }
$zip->close();

$entry = find_plugin_entry( $work );
if ( ! $entry ) { fwrite( STDERR, "Expected stockland-inventory.php not uniquely found.\n" ); exit( 4 ); }
$source_dir = dirname( $entry );
$header = file_get_contents( $entry );
if ( false === strpos( $header, 'Version:           16.2.18' ) && false === strpos( $header, 'Version: 16.2.18' ) ) {
	fwrite( STDERR, "Plugin header does not match 16.2.18.\n" ); exit( 4 );
}
if ( is_dir( $output_dir ) ) { remove_tree( $output_dir ); }
if ( ! mkdir( $output_dir, 0775, true ) ) { fwrite( STDERR, "Cannot create output directory.\n" ); exit( 2 ); }
$plugin_out = $output_dir . '/stockland-erp-agent';
copy_tree( $source_dir, $plugin_out );
$bridge = $root . '/integration/stockland-agent-bridge';
$provider_files = array(
	'class-stockland-agent-gateway.php',
	'class-stockland-agent-provider-interface.php',
	'class-stockland-agent-provider-config.php',
	'class-stockland-agent-attachment-intake.php',
	'class-stockland-agent-openai-provider.php',
	'class-stockland-agent-ollama-provider.php',
	'class-stockland-agent-builtin-provider.php',
	'class-stockland-agent-memory-store.php',
	'class-stockland-agent-observability.php',
	'class-stockland-agent-onemcp-abilities.php',
	'class-stockland-agent-route-store.php',
	'class-stockland-agent-capability-rate-limiter.php',
	'class-stockland-agent-registry-store.php',
);
foreach ( $provider_files as $provider_file ) {
	if ( ! copy( $bridge . '/' . $provider_file, $plugin_out . '/includes/' . $provider_file ) ) {
		fwrite( STDERR, "Missing required agent runtime source: " . $provider_file . PHP_EOL );
		exit( 4 );
	}
}
if ( ! copy( $root . '/config/providers.json', $plugin_out . '/includes/providers.json' ) ) {
	fwrite( STDERR, "Provider manifest copy failed." . PHP_EOL );
	exit( 4 );
}
copy( $bridge . '/assets/agent-panel.js', $plugin_out . '/assets/agent-panel.js' );
copy( $bridge . '/assets/agent-panel.css', $plugin_out . '/assets/agent-panel.css' );
copy( $bridge . '/class-stockland-developer-agent-admin.php', $plugin_out . '/includes/class-stockland-developer-agent-admin.php' );
copy( $bridge . '/assets/admin-agent.js', $plugin_out . '/assets/admin-agent.js' );
copy( $bridge . '/assets/admin-agent.css', $plugin_out . '/assets/admin-agent.css' );
copy( $root . '/config/operational-agent.schema.json', $plugin_out . '/includes/operational-agent.schema.json' );
copy( $root . '/config/operational-agent-defaults.json', $plugin_out . '/includes/operational-agent-defaults.json' );
copy( $root . '/config/operational-agent-registry.v2.schema.json', $plugin_out . '/includes/operational-agent-registry.v2.schema.json' );
$runtime_docs = $root . '/docs/operations/agent-runtime-security-and-operations.md';
if ( ! is_dir( $plugin_out . '/docs' ) ) { mkdir( $plugin_out . '/docs', 0775, true ); }
if ( ! copy( $runtime_docs, $plugin_out . '/docs/agent-runtime-security-and-operations.md' ) ) { fwrite( STDERR, "Agent runtime operations guide copy failed.\n" ); exit( 4 ); }
$onemcp_docs = $root . '/docs/operations/onemcp-stockland-erp-integration.md';
if ( is_file( $onemcp_docs ) && ! copy( $onemcp_docs, $plugin_out . '/docs/onemcp-stockland-erp-integration.md' ) ) { fwrite( STDERR, "OneMCP integration guide copy failed.\n" ); exit( 4 ); }
$device_bundle = $root . '/build/stockland-device-kit.min.js';
if ( ! is_file( $device_bundle ) ) { fwrite( STDERR, "Bundled camera/barcode/QR assets are missing. Run npm run build:devices first.\n" ); exit( 4 ); }
copy( $device_bundle, $plugin_out . '/assets/stockland-device-kit.min.js' );
$vendor_notices = $bridge . '/assets/vendor/THIRD-PARTY-NOTICES.txt';
if ( is_file( $vendor_notices ) ) {
	if ( ! is_dir( $plugin_out . '/assets/vendor' ) ) { mkdir( $plugin_out . '/assets/vendor', 0775, true ); }
	copy( $vendor_notices, $plugin_out . '/assets/vendor/THIRD-PARTY-NOTICES.txt' );
}

$bootstrap = $plugin_out . '/stockland-inventory.php';
$source = file_get_contents( $bootstrap );
$anchor = "require_once STOCKLAND_PLUGIN_DIR . 'includes/rest/class-rest-sop-library.php';";
if ( false === strpos( $source, $anchor ) ) { fwrite( STDERR, "Expected 16.2.18 include anchor not found.\n" ); exit( 4 ); }
$gateway_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-agent-gateway.php';";
$developer_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-developer-agent-admin.php';";
if ( false === strpos( $source, 'class-stockland-agent-gateway.php' ) ) {
	$source = str_replace( $anchor, $anchor . "\n" . $gateway_include . "\n" . $developer_include, $source );
} elseif ( false === strpos( $source, 'class-stockland-developer-agent-admin.php' ) ) {
	$source = str_replace( $gateway_include, $gateway_include . "\n" . $developer_include, $source );
}
file_put_contents( $bootstrap, $source );
$frontend = $plugin_out . '/includes/class-stockland-frontend.php';
if ( ! is_file( $frontend ) ) {
	fwrite( STDERR, "Standalone Stockland frontend source is missing.\\n" );
	exit( 4 );
}
$frontend_source = file_get_contents( $frontend );
$footer_hook = "<?php do_action( 'stockland_erp_frontend_footer' ); ?>";
if ( false === strpos( $frontend_source, $footer_hook ) ) {
	$closing_body = '</body>';
	$body_position = strrpos( $frontend_source, $closing_body );
	if ( false === $body_position ) {
		fwrite( STDERR, "Standalone ERP document closing body marker is missing.\\n" );
		exit( 4 );
	}
	$frontend_source = substr_replace( $frontend_source, $footer_hook . "\\n" . $closing_body, $body_position, strlen( $closing_body ) );
	file_put_contents( $frontend, $frontend_source );
}

$zip_path = $output_dir . '/STOCKLAND_ERP_16.2.18_AGENT_WORKBENCH.zip';
$build = new ZipArchive();
if ( true !== $build->open( $zip_path, ZipArchive::CREATE | ZipArchive::OVERWRITE ) ) { fwrite( STDERR, "Cannot create output ZIP.\n" ); exit( 5 ); }
$iterator = new RecursiveIteratorIterator( new RecursiveDirectoryIterator( $plugin_out, FilesystemIterator::SKIP_DOTS ), RecursiveIteratorIterator::LEAVES_ONLY );
foreach ( $iterator as $file ) {
	if ( $file->isFile() ) {
		$relative = substr( $file->getPathname(), strlen( $plugin_out ) + 1 );
		$build->addFile( $file->getPathname(), str_replace( DIRECTORY_SEPARATOR, '/', $relative ) );
	}
}
$build->close();
echo json_encode( array( 'status' => 'BUILD_CREATED', 'source_sha256' => $actual_hash, 'plugin_version' => '16.2.18', 'overlay_version' => '0.3.0', 'output_zip' => $zip_path, 'output_sha256' => hash_file( 'sha256', $zip_path ) ), JSON_PRETTY_PRINT ) . PHP_EOL;

function find_plugin_entry( $directory ) {
	$matches = array();
	$iterator = new RecursiveIteratorIterator( new RecursiveDirectoryIterator( $directory, FilesystemIterator::SKIP_DOTS ) );
	foreach ( $iterator as $file ) {
		if ( $file->isFile() && 'stockland-inventory.php' === $file->getFilename() ) { $matches[] = $file->getPathname(); }
	}
	return 1 === count( $matches ) ? $matches[0] : false;
}
function copy_tree( $source, $destination ) {
	if ( ! is_dir( $destination ) && ! mkdir( $destination, 0775, true ) ) { throw new RuntimeException( 'Cannot create output path.' ); }
	$iterator = new RecursiveIteratorIterator( new RecursiveDirectoryIterator( $source, FilesystemIterator::SKIP_DOTS ), RecursiveIteratorIterator::SELF_FIRST );
	foreach ( $iterator as $item ) {
		$target = $destination . DIRECTORY_SEPARATOR . $iterator->getSubPathName();
		if ( $item->isDir() ) { if ( ! is_dir( $target ) ) { mkdir( $target, 0775, true ); } }
		elseif ( ! copy( $item->getPathname(), $target ) ) { throw new RuntimeException( 'Copy failed.' ); }
	}
}
function remove_tree( $directory ) {
	if ( ! is_dir( $directory ) ) { return; }
	$iterator = new RecursiveIteratorIterator( new RecursiveDirectoryIterator( $directory, FilesystemIterator::SKIP_DOTS ), RecursiveIteratorIterator::CHILD_FIRST );
	foreach ( $iterator as $item ) { $item->isDir() ? rmdir( $item->getPathname() ) : unlink( $item->getPathname() ); }
	rmdir( $directory );
}
