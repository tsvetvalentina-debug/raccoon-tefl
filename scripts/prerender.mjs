// Writes the English page text straight into index.html, so search engines and AI tools
// that do not run JavaScript can still read the page. The page script still fills in the
// texts on load (and switches to Russian), so visitors see no difference.
// Also writes the JSON-LD (Organization, Service, FAQPage) into <head>.
// Run before every push after changing texts:  node scripts/prerender.mjs
import { readFileSync, writeFileSync } from 'node:fs';

const FILE = new URL('../index.html', import.meta.url);
let html = readFileSync(FILE, 'utf8');

// 1. read the text table T (from "const T={" up to the calculator schools block)
const a = html.indexOf('const T={');
const b = html.indexOf('/* three schools for the calculator');
if (a < 0 || b < 0) throw new Error('text table not found');
const T = new Function(html.slice(a, b) + '\nreturn T;')();
const en = T.en;

const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const plain = s => String(s).replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim();

// 2. data-i = text, data-h = html (only real tags, not CSS rules)
html = html.replace(/(<([a-z0-9]+)\b[^>]*\sdata-i="([^"]+)"[^>]*>)([^<]*)(<\/\2>)/g,
  (m, open, tag, key, _old, close) => typeof en[key] === 'string' ? open + esc(en[key]) + close : m);
html = html.replace(/(<([a-z0-9]+)\b[^>]*\sdata-h="([^"]+)"[^>]*>)([\s\S]*?)(<\/\2>)/g,
  (m, open, tag, key, _old, close) => typeof en[key] === 'string' ? open + en[key] + close : m);

// 3. blocks the script builds: FAQ questions, first answer, route steps (phone list)
const block = (id, inner) => {
  const re = new RegExp(`(id="${id}">)(?:<!--pre-->[\\s\\S]*?<!--/pre-->)?`);
  if (!re.test(html)) throw new Error('missing #' + id);
  html = html.replace(re, `$1<!--pre-->${inner}<!--/pre-->`);
};
block('qs', en.faq.map(([q], i) => `<button class="q">${i === 0 ? `<mark>${q}</mark>` : q}<span>+</span></button>`).join(''));
block('ans', `<h3>${en.ansH}</h3><div>${en.ansP}</div>`);
block('msteps', en.steps.map(([h, p], i, all) => `<li><div><h3>${h}${i === all.length - 1 ? '!' : ''}</h3><p>${p}</p></div></li>`).join(''));

// 4. JSON-LD
const URL0 = 'https://raccoontefl.com/';
const ld = [
  { '@context': 'https://schema.org', '@type': 'Organization', '@id': URL0 + '#org', name: 'Raccoon TEFL', url: URL0,
    logo: URL0 + 'og-image.png', description: plain(en.heroP), sameAs: ['https://t.me/raccoon_tefl'] },
  { '@context': 'https://schema.org', '@type': 'Service', name: 'TEFL / TESOL certificate help', serviceType: 'TEFL and TESOL course selection and support',
    provider: { '@id': URL0 + '#org' }, areaServed: 'Worldwide', availableLanguage: ['English', 'Russian'], url: URL0,
    description: plain(en.heroP) },
  { '@context': 'https://schema.org', '@type': 'FAQPage',
    mainEntity: en.faq.map(([q, ans]) => ({ '@type': 'Question', name: plain(q), acceptedAnswer: { '@type': 'Answer', text: plain(ans) } })) },
];
const ldTag = `<script type="application/ld+json" id="ld">${JSON.stringify(ld).replace(/</g, '\\u003c')}</script>`;
if (/<script type="application\/ld\+json" id="ld">[\s\S]*?<\/script>/.test(html))
  html = html.replace(/<script type="application\/ld\+json" id="ld">[\s\S]*?<\/script>/, ldTag);
else html = html.replace('</head>', ldTag + '\n</head>');

writeFileSync(FILE, html);
console.log('prerendered:', en.faq.length, 'FAQ,', en.steps.length, 'steps');
