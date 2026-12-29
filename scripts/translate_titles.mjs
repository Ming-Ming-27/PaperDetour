// Node 22, from the repository root:
// npm install --ignore-scripts --no-save --no-package-lock @huggingface/transformers@3.8.1
// node scripts/translate_titles.mjs
// The runner downloads the ONNX model. Title text stays on the runner.
import { readFile, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const MODEL = 'Xenova/opus-mt-en-zh';
const REVISION = '046f55aec303cdee3e0318604406d4df20f1e8ea';

// Apply terminology fixes only when the corresponding English term is present.
const terms = [
  [/\bimage registration\b/i, /图[像象]注册|影像注册/g, '图像配准'],
  [/\bfeature matching\b/i, /特征配对|特性匹配/g, '特征匹配'],
  [/\bpoint clouds?\b/i, /点云层|点状云/g, '点云'],
  [/\breinforcement learning\b/i, /加强学习|增强学习/g, '强化学习'],
  [/\btransfer learning\b/i, /转移学习|转让学习/g, '迁移学习'],
  [/\bdeep learning\b/i, /深入学习|深层学习/g, '深度学习'],
  [/\blarge language models?\b/i, /大型语言模型/g, '大语言模型'],
  [/\bcomputer vision\b/i, /计算机视力|电脑视觉/g, '计算机视觉'],
];

function clean(source, text) {
  if (typeof text !== 'string' || text.length > 800 || /\p{C}/u.test(text)) return '';
  let zh = text.trim().replace(/\s+/gu, ' ')
    .replace(/(\p{Script=Han}) +(?=\p{Script=Han})/gu, '$1')
    .replace(/ *([，。！？；：、]) */gu, '$1')
    .replace(/(\p{Script=Han}) *[:,] */gu, (s) => s[0] + (s.includes(':') ? '：' : '，'));
  for (const [condition, mistake, correction] of terms) {
    if (condition.test(source)) zh = zh.replace(mistake, correction);
  }
  // Reject language tags, stray scripts and loops, including long repeated clauses.
  const normalized = zh.normalize('NFKC');
  if (zh === source || !/[\u4e00-\u9fff]{2}/u.test(normalized) ||
      /[<>\ufffd]|(?:https?|javascript|data)\s*:|^\s*(?:中文|英文|Chinese|English|zh|en)\s*:/iu.test(normalized) ||
      /(?![a-zA-Z\u4e00-\u9fff])\p{L}/u.test(normalized) ||
      zh.length > Math.min(400, Math.max(50, source.length * 1.5))) return '';
  const compact = normalized.toLowerCase().replace(/[\s,，、;。:!?.-]+/gu, '');
  if (/(.+?)\1{3}/u.test(compact)) return '';
  return zh;
}

export async function translateTitle(translate, title) {
  const source = title.trim().replace(/\s+/gu, ' ');
  for (const beams of [1, 3]) {
    try {
      const [result] = await translate(source, {
        max_new_tokens: 160, num_beams: beams, do_sample: false, no_repeat_ngram_size: 5,
      });
      const zh = clean(source, result?.translation_text);
      if (zh) return zh;
    } catch (error) {
      console.warn('Title inference error:', error.name);
    }
  }
  return '';
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const input = JSON.parse((await readFile('titles.json', 'utf8')).replace(/^\uFEFF/, ''));
  if (!Array.isArray(input) || !input.every(title => typeof title === 'string')) {
    throw new TypeError('Expected titles.json to contain an array of strings');
  }
  const titles = [...new Set(input)].filter(title => /[a-z]{2}/i.test(title) && title.length <= 500);
  const translations = Object.create(null);
  if (titles.length) {
    const { pipeline } = await import('@huggingface/transformers');
    const translate = await pipeline('translation', MODEL, {
      revision: REVISION,
      dtype: 'q8',
      device: 'cpu',
      cache_dir: join(homedir(), '.cache', 'paperdetour'),
    });
    try {
      for (const title of titles) {
        const zh = await translateTitle(translate, title);
        if (zh) translations[title] = zh;
      }
    } finally {
      await translate.dispose();
    }
  }
  const count = Object.keys(translations).length;
  await writeFile('translations.json', JSON.stringify(translations, null, 2) + '\n', 'utf8');
  console.log('Chinese titles:', count, 'of', titles.length);
  if (titles.length && !count) throw new Error('No valid Chinese translations generated');
}
