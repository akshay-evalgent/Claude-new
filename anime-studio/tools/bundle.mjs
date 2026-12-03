// Bundle a world into one self-contained HTML fragment (scripts inlined, no <html>/<head>/<body> shell),
// ready to publish as a single page.   node tools/bundle.mjs worlds/mountain-lake out.html
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';

const [dir, out] = process.argv.slice(2);
if (!dir || !out) { console.error('usage: node tools/bundle.mjs <world-dir> <out.html>'); process.exit(1); }
const html = readFileSync(join(dir, 'index.html'), 'utf8');
const head = html.match(/<head>([\s\S]*?)<\/head>/)[1].replace(/<meta (charset|name="viewport")[^>]*>\s*/g, '');
let body = html.match(/<body>([\s\S]*?)<\/body>/)[1];
body = body.replace(/<script src="(?!https?:)([^"]+)"><\/script>/g, (_, src) =>
  `<script>\n${readFileSync(join(dirname(join(dir, 'index.html')), src), 'utf8').replace(/<\/script/g, '<\\/script')}\n</script>`);
writeFileSync(out, head.trim() + '\n' + body.trim() + '\n');
console.log('wrote', out);
