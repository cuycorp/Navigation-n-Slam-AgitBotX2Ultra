// Render docs/report/report.md as one flowing HTML document (A4 when printed), for export.sh.
// Usage: node render.js <markdown-it dir> <report.md> <style.css> <out.html>
const [mdDir, src, css, out] = process.argv.slice(2);
const fs = require('fs');
const md = require(mdDir)({ html: true, linkify: false, typographer: false });
let text = fs.readFileSync(src, 'utf8');
text = text.replace(/^---\n[\s\S]*?\n---\n/, '');          // drop the Marp front matter, if any
text = text.split(/(^```[\s\S]*?^```)/m).map((part, i) => i % 2 ? part : part.replace(/^---\s*$/gm, '')).join('');  // old slide breaks (outside code blocks)
let html = md.render(text);
// optional: images become numbered figures with their alt text as caption (used by the summary)
if (process.env.CAPTIONS) {
  let n = 0;
  html = html.replace(/<p><img src="([^"]+)" alt="([^"]*)"><\/p>/g,
    (m, src, alt) => { const k = alt.match(/^(\d+)\|\s*(.*)$/); const num = k ? k[1] : ++n; const cap = k ? k[2] : alt;
      return `<figure><img src="${src}" alt="${cap}"><figcaption>Fig. ${num}: ${cap}.</figcaption></figure>`; });
}
// long names in code spans may break only after "_" or "/"
html = html.replace(/<code>([^<]*)<\/code>/g, (m, t) => '<code>' + t.replace(/([_\/])/g, '$1<wbr>') + '</code>');
// new page only before Part 2, Part 3 and the Resources
html = html.replace(/<h2>(Part 2|Part 3|Resources)/g, '<h2 class="newpage">$1');
const page = `<!doctype html><html><head><meta charset="utf-8"><title>Report</title>
<style>${fs.readFileSync(css, 'utf8')}</style></head><body>${html}</body></html>`;
fs.writeFileSync(out, page);
