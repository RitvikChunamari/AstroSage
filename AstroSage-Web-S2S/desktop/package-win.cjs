const { packager } = require('@electron/packager');
const path = require('node:path');

(async () => {
  console.log('Packaging AstroSage Electron shell for Windows (x64)...');
  const result = await packager({
    dir: __dirname,
    name: 'AstroSage',
    platform: 'win32',
    arch: 'x64',
    out: path.join(__dirname, 'release'),
    overwrite: true,
    asar: true,
    icon: path.join(__dirname, 'icon.ico'),
    win32metadata: {
      CompanyName: 'AstroSage',
      FileDescription: 'AstroSage - Interactive AI & Planetarium Trivia',
      OriginalFilename: 'AstroSage.exe',
      ProductName: 'AstroSage',
      InternalName: 'AstroSage'
    },
    ignore: [
      /^\/runtime($|\/)/,
      /^\/release($|\/)/,
      /^\/\.win-cache($|\/)/,
      /stage-runtime.*\.py$/,
      /build-.*-installer\.py$/,
      /mac-installer\.swift$/,
      /installer\.nsi$/,
      /fetch-payload\.ps1$/,
      /capture-.*\.cjs$/,
      /package.*\.cjs$/,
      /\.spec$/,
      /\.icns$/,
      /\.iconset($|\/)/,
      /make-icon\.swift$/,
      /\.DS_Store$/
    ]
  });
  console.log('Electron Windows package ready at:', result[0]);
})().catch(error => {
  console.error('Packaging failed:', error);
  process.exit(1);
});
