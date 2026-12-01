import { build } from 'esbuild';

await build({
  entryPoints: ['integration/stockland-agent-bridge/device-vendor-entry.js'],
  outfile: 'build/stockland-device-kit.min.js',
  bundle: true,
  minify: true,
  platform: 'browser',
  format: 'iife',
  target: ['es2020'],
  legalComments: 'none',
  sourcemap: false
});
console.log('Built pinned Stockland camera/QR/Code128 device kit.');
