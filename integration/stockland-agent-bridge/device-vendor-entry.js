import JsBarcode from 'jsbarcode';
import encodeQR from 'qr';
import decodeQR from 'qr/decode.js';

const StocklandDeviceKit = {
  generateBarcode(svgElement, sku) {
    if (!(svgElement instanceof SVGElement)) throw new TypeError('An SVG element is required.');
    if (typeof sku !== 'string' || !/^[A-Za-z0-9._/-]{1,64}$/.test(sku)) throw new TypeError('The Stockland SKU is not a safe Code 128 value.');
    JsBarcode(svgElement, sku, {
      format: 'CODE128',
      displayValue: true,
      font: 'monospace',
      fontSize: 13,
      height: 46,
      margin: 8,
      textMargin: 4,
      lineColor: '#111827',
      background: '#ffffff'
    });
    return true;
  },
  generateQrSvg(payload) {
    if (typeof payload !== 'string' || payload.length > 128) throw new TypeError('QR payload must be a short validated Stockland item token.');
    return encodeQR(payload, 'svg', { ecc: 'medium', border: 4, scale: 4, optimize: true });
  },
  decodeQrImageData(imageData) {
    if (!imageData || !Number.isInteger(imageData.width) || !Number.isInteger(imageData.height) || !imageData.data) throw new TypeError('Valid canvas ImageData is required.');
    return decodeQR({ width: imageData.width, height: imageData.height, data: imageData.data }, { effort: 1, timeLimit: 24 });
  }
};
window.StocklandDeviceKit = Object.freeze(StocklandDeviceKit);
