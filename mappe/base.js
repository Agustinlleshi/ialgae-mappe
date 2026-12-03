// iAlgae Maps - crea base.json: stili giorno/notte per le mappe offline (schema Protomaps),
// simboli e caratteri, tutto in un file che il telefono scarica una volta sola.
// Uso: node base.js cartella-assets base.json
const fs = require('fs'), path = require('path');
const pm = require('@protomaps/basemaps');
const [assets, dest] = process.argv.slice(2);

// colori vicini allo stile online (OpenFreeMap Liberty di giorno, Fiord di notte)
const GIORNO = Object.assign({}, pm.LIGHT, {
  background: '#f8f4f0', earth: '#f8f4f0', water: '#a0c8f0', ocean_label: '#5d7ea8',
  park_a: '#d8e8c8', park_b: '#c6dfb3', wood_a: '#d3e5c5', wood_b: '#bcd8a8', scrub_a: '#e0ead3', scrub_b: '#d3e2c3',
  hospital: '#f2e3e1', school: '#f0e8dc', industrial: '#ebe5dd', pedestrian: '#f3efe9', zoo: '#d8e8c8',
  sand: '#f3ecd8', beach: '#f6eecf', glacier: '#f4f8fb', aerodrome: '#e8e6ef', runway: '#d9d7e3', military: '#efe5e1',
  buildings: '#e2dbd2',
  highway: '#ffc978', highway_casing_early: '#e2a35a', highway_casing_late: '#e2a35a',
  major: '#ffeaa6', major_casing_early: '#e3c88b', major_casing_late: '#e3c88b',
  link: '#ffe3a3', link_casing: '#e3c88b',
  minor_a: '#ffffff', minor_b: '#ffffff', minor_casing: '#ddd6cc', minor_service: '#ffffff', minor_service_casing: '#e3ddd4',
  other: '#f6f3ee',
  bridges_highway: '#ffc978', bridges_highway_casing: '#d99a50', bridges_major: '#ffeaa6', bridges_major_casing: '#d9bd80',
  bridges_link: '#ffe3a3', bridges_link_casing: '#d9bd80', bridges_minor: '#ffffff', bridges_minor_casing: '#d6cfc5',
  railway: '#b9b2ab', boundaries: '#a99cbc',
  city_label: '#333333', city_label_halo: '#ffffff', subplace_label: '#6b6b6b', subplace_label_halo: '#ffffff',
  state_label: '#9a8fad', state_label_halo: '#ffffff', country_label: '#6e6284',
  roads_label_minor: '#666666', roads_label_minor_halo: '#ffffff', roads_label_major: '#555555', roads_label_major_halo: '#ffffff',
  landcover: Object.assign({}, pm.LIGHT.landcover, { forest: 'rgba(207,228,195,1)', farmland: 'rgba(238,240,222,1)', grassland: 'rgba(222,236,207,1)', urban_area: 'rgba(240,235,228,1)' }),
});
const NOTTE = Object.assign({}, pm.DARK, {
  background: '#45516e', earth: '#45516e', water: '#38435c', ocean_label: '#8fa0c4',
  park_a: '#3e5361', park_b: '#3e5361', wood_a: '#3d5260', wood_b: '#3d5260', scrub_a: '#435466', scrub_b: '#435466',
  buildings: '#3c4760', other: '#55617c',
  highway: '#8a94b3', highway_casing_early: '#2f3a52', highway_casing_late: '#2f3a52',
  major: '#6e7ba0', major_casing_early: '#33405a', major_casing_late: '#33405a', link: '#6e7ba0',
  minor_a: '#5a6788', minor_b: '#5a6788', minor_service: '#55617f',
  bridges_highway: '#8a94b3', bridges_major: '#6e7ba0', bridges_minor: '#5a6788',
  city_label: '#e8ecf5', city_label_halo: '#2f3a52', subplace_label: '#b6bfd4', subplace_label_halo: '#2f3a52',
  roads_label_minor: '#c3cad8', roads_label_minor_halo: '#2f3a52', roads_label_major: '#d5dbe6', roads_label_major_halo: '#2f3a52',
  country_label: '#c3cad8', state_label: '#9aa5bf', boundaries: '#8a94b3',
  hospital: '#4d5774', school: '#4a5572', industrial: '#46516c', pedestrian: '#4c5874', zoo: '#3e5361', military: '#4a5068',
  aerodrome: '#4a5470', runway: '#5a6585', sand: '#52596e', beach: '#545b70', glacier: '#5d6884', pier: '#55617c',
  minor_casing: '#3d4864', minor_service_casing: '#3d4864', link_casing: '#3d4864',
  bridges_minor_casing: '#3a4560', bridges_major_casing: '#33405a', bridges_highway_casing: '#2f3a52', bridges_link_casing: '#33405a', bridges_other_casing: '#3a4560', bridges_other: '#55617c',
  tunnel_minor: '#4c5874', tunnel_major: '#56628a', tunnel_highway: '#66729a', tunnel_link: '#56628a', tunnel_other: '#4c5874',
  tunnel_minor_casing: '#3d4864', tunnel_major_casing: '#3d4864', tunnel_highway_casing: '#3d4864', tunnel_link_casing: '#3d4864', tunnel_other_casing: '#3d4864',
  railway: '#7c87a6', address_label: '#aeb7cc', address_label_halo: '#2f3a52',
  landcover: Object.assign({}, pm.DARK.landcover, { forest: 'rgba(62,83,97,1)', farmland: 'rgba(72,86,108,1)', grassland: 'rgba(66,84,100,1)', urban_area: 'rgba(74,84,110,1)', scrub: 'rgba(68,84,102,1)', barren: 'rgba(80,88,110,1)', glacier: 'rgba(93,104,132,1)' }),
});

function stile(nome, flavor, sprite) {
  return {
    version: 8, name: nome, sprite: sprite, glyphs: 'ialgaebase://font/{fontstack}/{range}',
    sources: { protomaps: { type: 'vector', url: 'pmtiles://protomaps', attribution: '© OpenStreetMap' } },
    layers: pm.layers('protomaps', flavor, { lang: 'it' }),
  };
}
const b64 = f => fs.readFileSync(f).toString('base64');
const base = { v: 2, schema: 'protomaps', fonts: {}, sprites: {}, spriteMap: { light: 'sprite_light', dark: 'sprite_dark' },
  styles: { liberty: stile('iAlgae giorno', GIORNO, 'light'), fiord: stile('iAlgae notte', NOTTE, 'dark') },
  attribution: 'Dati © OpenStreetMap contributors (ODbL) · Protomaps · Noto Sans (OFL)' };
for (const s of ['light', 'dark']) for (const r of ['', '@2x']) {
  base.sprites[`sprite_${s}${r}.json`] = fs.readFileSync(path.join(assets, `sprite_${s}${r}.json`), 'utf8');
  base.sprites[`sprite_${s}${r}.png`] = b64(path.join(assets, `sprite_${s}${r}.png`));
}
for (const f of fs.readdirSync(assets)) {
  const d = path.join(assets, f); if (!fs.statSync(d).isDirectory()) continue;
  for (const g of fs.readdirSync(d)) if (g.endsWith('.pbf')) base.fonts[f + '/' + g.replace('.pbf', '')] = b64(path.join(d, g));
}
fs.writeFileSync(dest, JSON.stringify(base));
console.log('base.json', (fs.statSync(dest).size / 1e6).toFixed(1), 'MB ·', Object.keys(base.fonts).length, 'caratteri ·', base.styles.liberty.layers.length, 'livelli');
