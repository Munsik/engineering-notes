// 사이트의 언어 규칙입니다. 한국어가 원본이고 루트에, 영어 번역은 /en/ 아래에 둡니다.
//
// - 페이지 id: 한국어 'data/01-segments', 영어 'en/data/01-segments'. 홈은 '' 와 'en'입니다.
// - site-areas.mjs의 dir는 언어와 상관없는 기본 id(한국어 id)입니다. 영어 페이지는 앞에 'en/'만 붙습니다.
// - 영어 글은 같은 경로의 한국어 글을 번역한 것이고, frontmatter translatedFrom에 번역할 때의 commit을 적습니다.
//   한국어 원본이 그 뒤에 바뀌면 scripts/check-translations.mjs와 글 위 안내가 알려 줍니다.
// - 번역이 없는 영어 주소는 Starlight가 한국어 내용으로 채운 fallback 페이지입니다.
//   src/route-middleware.ts가 이 페이지를 검색엔진과 sidebar에서 빼고, 한국어 원본을 canonical로 지정합니다.

export const defaultLocale = 'ko';
export const locales = ['ko', 'en'];
export const langOf = { ko: 'ko', en: 'en' };

const EN = 'en';

/** 페이지 id의 언어 */
export const localeOfId = (id = '') => (id === EN || id.startsWith(`${EN}/`) ? 'en' : 'ko');

/** 'en/data/01-segments' -> 'data/01-segments', 'en' -> '' */
export const baseIdOf = (id = '') => (id === EN ? '' : id.startsWith(`${EN}/`) ? id.slice(EN.length + 1) : id);

/** 기본 id에 언어를 붙입니다. ('data', 'en') -> 'en/data', ('', 'en') -> 'en' */
export const localizedId = (baseId, locale) => (locale === 'en' ? (baseId ? `${EN}/${baseId}` : EN) : baseId);

/** Starlight route의 locale 값(undefined | 'en')을 'ko' | 'en'으로 바꿉니다. */
export const toLocale = (routeLocale) => (routeLocale === 'en' ? 'en' : 'ko');

// 직접 만든 컴포넌트와 파일에 쓰는 UI 문자열입니다. Starlight 기본 UI 문자열은 Starlight가 번역합니다.
const strings = {
  ko: {
    areaNav: '주제별 시리즈',
    trailNav: '위치',
    areaOverview: '{name} 개요',
    overview: '개요',
    collectionGo: '시리즈 보기',
    articleCount: '글 {n}편',
    upcomingNew: '새 시리즈',
    upcomingExisting: '시리즈에 추가',
    // 홈 "최근 글"(src/components/RecentActivity.astro)
    filterAll: '전체',
    filterNew: '새 글',
    filterUpdate: '업데이트',
    filterLabel: '목록 거르기',
    colDate: '날짜',
    colKind: '구분',
    colTitle: '제목',
    colSeries: '시리즈',
    listLabel: '최근 글 목록',
    kindNew: '새 글',
    kindUpdate: '업데이트',
    groupCount: '글 {n}편',
    prev: '이전',
    next: '다음',
    pageOf: '{from}–{to} / {total}',
    empty: '해당하는 글이 없습니다',
    rss: 'RSS로 받기',
    monthsTitle: '월별 작성 기록',
    monthsLabel: '월별 작성 기록. 달을 누르면 그달의 글만 목록에 남습니다.',
    thisMonth: '이번 달',
    nextMonth: '다음 달',
    monthShort: '{m}월',
    monthLong: '{y}년 {m}월',
    monthTip: '{month} 글 보기',
    monthEmpty: '{month}, 올라온 글 없음',
    less: '적음',
    more: '많음',
    lastUpdate: '마지막 업데이트 {date}',
    dayLabel: '{m}월 {d}일',
    filterMonth: '{month} 글',
    filterGroup: '{date} 업데이트한 글 {n}편',
    filterVersion: '{name} {n}편',
    clearFilter: '거르기 해제',
    versionsTitle: 'Elastic Stack에서 확인한 버전',
    versionsLine: '가장 최근 버전은 {v}이고, {n}편이 이 버전에서 확인한 내용까지 담고 있습니다.',
    versionsHow: '확인 기준 보기',
    versionsNote: 'lab에서 직접 실행해 확인한 버전 가운데 가장 최근 것을 셉니다. 공식 문서 기준은 실측 없이 문서와 API reference로 확인한 글입니다. 띠를 누르면 그 글만 위 목록에 남습니다.',
    versionsLabel: '확인한 버전으로 거르기',
    versionAt: '{v}에서 확인',
    versionOlder: '{v} 이하에서 확인',
    versionDocs: '공식 문서 기준',
    versionPosts: '{name}한 글',
    // 홈 "주제별 시리즈"(src/components/AreaSections.astro)
    mapLabel: '{name} 기술 지도. 단계를 누르면 그 단계를 다루는 시리즈만 밝게 보입니다.',
    mapReset: '모든 시리즈 다시 보기',
    copy: '복사',
    copied: '복사됨',
    copyFailed: '복사 실패',
    staleTranslation: '',
  },
  en: {
    areaNav: 'Topics',
    trailNav: 'Breadcrumb',
    areaOverview: '{name} overview',
    overview: 'Overview',
    collectionGo: 'View series',
    articleCount: '{n} articles',
    upcomingNew: 'New series',
    upcomingExisting: 'Adds to this series',
    filterAll: 'All',
    filterNew: 'New',
    filterUpdate: 'Updated',
    filterLabel: 'Filter the list',
    colDate: 'Date',
    colKind: 'Type',
    colTitle: 'Title',
    colSeries: 'Series',
    listLabel: 'Recent articles',
    kindNew: 'New',
    kindUpdate: 'Updated',
    groupCount: '{n} articles',
    prev: 'Previous',
    next: 'Next',
    pageOf: '{from}–{to} of {total}',
    empty: 'No articles match',
    rss: 'Subscribe via RSS',
    monthsTitle: 'Monthly activity',
    monthsLabel: 'Monthly activity. Select a month to show only that month in the list.',
    thisMonth: 'This month',
    nextMonth: 'Next month',
    monthShort: '{mon}',
    monthLong: '{mon} {y}',
    monthTip: 'Show {month}',
    monthEmpty: '{month}, no articles',
    less: 'Less',
    more: 'More',
    lastUpdate: 'Last update {date}',
    dayLabel: '{mon} {d}',
    filterMonth: '{month}',
    filterGroup: 'Updated on {date}: {n}',
    filterVersion: '{name}: {n}',
    clearFilter: 'Clear filter',
    versionsTitle: 'Elastic Stack versions checked',
    versionsLine: 'The newest version is {v}, and {n} articles include what I checked on it.',
    versionsHow: 'How I check',
    versionsNote: 'Counts the newest version I ran each article on in a lab. Documentation only means checked against the docs and API reference without a lab run. Select a band to show only those articles above.',
    versionsLabel: 'Filter by version checked',
    versionAt: 'Checked on {v}',
    versionOlder: 'Checked on {v} or earlier',
    versionDocs: 'Documentation only',
    versionPosts: '{name}',
    mapLabel: '{name} map. Select a stage to highlight the series that cover it.',
    mapReset: 'Show all series',
    copy: 'Copy',
    copied: 'Copied',
    copyFailed: 'Copy failed',
    staleTranslation: 'The Korean original has been updated since this translation. Some details may differ until the translation is refreshed.',
  },
};

// 자리 표시({n} 등)를 채우지 않은 문구입니다. 브라우저에서 채울 문구를 넘길 때 씁니다.
export const raw = (locale, key) => strings[locale]?.[key] ?? strings.ko[key] ?? key;

export const t = (locale, key, vars = {}) =>
  (strings[locale]?.[key] ?? strings.ko[key] ?? key).replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? ''));
