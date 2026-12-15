// 모바일 XML 뷰어가 <loc>과 <lastmod>를 붙여 표시하지 않도록 태그 사이만 띄웁니다.
// 각 값과 XML 구조를 그대로 두고, CSS를 지원하는 뷰어에서는 행으로 구분합니다.
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';

for (const name of readdirSync('dist').filter((name) => /^sitemap-(index|\d+)\.xml$/.test(name))) {
  const path = `dist/${name}`;
  const xml = readFileSync(path, 'utf8');
  if (xml.includes('<?xml-stylesheet')) continue;
  const formatted = xml
    .replace(/^(<\?xml [^?]+\?>)/, '$1\n<?xml-stylesheet type="text/css" href="sitemap.css"?>\n')
    .replaceAll('</loc><lastmod>', '</loc>\n<lastmod>')
    .replace(/<\/(url|sitemap)>/g, '$&\n');
  writeFileSync(path, formatted);
}
