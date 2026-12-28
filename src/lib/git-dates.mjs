// 글 파일의 처음 공개 시점과 마지막 수정 시점을 git 이력에서 읽습니다.
// JSON-LD(datePublished, dateModified), sitemap의 lastmod, RSS의 pubDate, 홈 컬렉션 카드의 최종 수정일이 같은 값을 씁니다.
// GitHub Actions는 fetch-depth: 0으로 전체 이력을 가져오므로 배포 결과에도 같은 값이 나옵니다.
// git 이력이 없는 파일(아직 커밋하지 않은 새 글)은 undefined를 돌려줍니다.
import { execFileSync } from 'node:child_process';

const cache = new Map();
const calendar = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Seoul' });
export const publicationDay = (date) => calendar.format(date);

const git = (args) => {
  try {
    return execFileSync('git', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
  } catch {
    return '';
  }
};

const toDate = (text) => (text ? new Date(text) : undefined);

export function gitDates(filePath) {
  if (cache.has(filePath)) return cache.get(filePath);
  // 파일을 처음 추가한 commit. 이름을 바꾼 경우도 따라갑니다.
  const additions = ['--follow', '--diff-filter=A', '--format=%cI', '--', filePath];
  // A file first added by a merge has no ordinary A entry. Compare its parents
  // separately only in that case so existing publication dates stay unchanged.
  const created = (git(['log', ...additions]) || git(['log', '-m', ...additions])).split('\n').pop();
  // Follow the release branch for revisions. A draft can be edited for days
  // before its merge makes the revision visible to readers.
  const modified = git(['log', '-1', '--first-parent', '--format=%cI', '--', filePath]);
  const dates = { published: toDate(created), modified: toDate(modified) };
  cache.set(filePath, dates);
  return dates;
}
