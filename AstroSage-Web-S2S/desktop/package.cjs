const { packager } = require('@electron/packager');
const path = require('node:path');
(async () => {
 const result = await packager({ dir: __dirname, name: 'AstroSage', appBundleId: 'org.astrosage.planetarium', appCategoryType: 'public.app-category.education',
  platform: 'darwin', arch: 'arm64', out: path.join(__dirname,'release'), overwrite: true, asar: true,
  icon: path.join(__dirname,'AstroSage'),
  ignore: [/^\/runtime($|\/)/,/^\/release($|\/)/,/^\/\.win-cache($|\/)/,/stage-runtime.*\.py$/, /build-.*-installer\.py$/, /mac-installer\.swift$/, /package.*\.cjs$/, /installer\.nsi$/, /fetch-payload\.ps1$/, /capture-.*\.cjs$/, /\.spec$/],
  extraResource: [path.join(__dirname,'runtime')],
  extendInfo: { NSMicrophoneUsageDescription: 'AstroSage uses the microphone to answer your spoken astronomy questions on this Mac.', NSHighResolutionCapable: true, LSMinimumSystemVersion: '13.0' },
 });
 console.log(result.join('\n'));
})().catch(error=>{ console.error(error); process.exit(1); });
