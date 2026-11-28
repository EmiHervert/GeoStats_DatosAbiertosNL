// Incrusta dashboard_data.json y app.js en index.html y arma dashboard_final.html
const fs = require('fs');

const html = fs.readFileSync('index.html', 'utf-8');
const js = fs.readFileSync('app.js', 'utf-8');
const dataStr = fs.readFileSync('dashboard_data.json', 'utf-8');

// Se valida el JSON y se escapa "<" para que nada dentro de los datos cierre la etiqueta <script>
const data = JSON.stringify(JSON.parse(dataStr)).replace(/</g, '\\u003c');

// Se usan funciones de reemplazo para que "$" en los datos no se interprete como patrón
let out = html.replace('__DATA_JSON__', () => data).replace('__APP_JS__', () => js);
fs.writeFileSync('dashboard_final.html', out, 'utf-8');
console.log('dashboard_final.html generado,', out.length, 'bytes');
