// 홈의 "다음에 쓸 글" 목록입니다. 아직 발행하지 않은 주제를 쓰려는 순서대로 둡니다.
//
// - 순서와 제목은 planning/ROADMAP.md의 진행 단계와 TO-DO를 따릅니다. ROADMAP을 바꾸면 여기도 같이 바꿉니다.
// - 글을 발행하면 그 주제를 이 목록에서 뺍니다. 그룹의 주제가 모두 빠지면 그룹도 지웁니다.
// - area는 주제가 속할 영역의 dir(src/site-areas.mjs)입니다. 공개 영역이 둘 이상일 때만 화면에 영역 이름이 함께 나옵니다.
// - axis는 홈 컬렉션 카드와 같은 문제 축 이름입니다.
// - collection은 이미 공개한 컬렉션에 글을 더할 때만 그 폴더(src/site-areas.mjs의 컬렉션 dir)를 씁니다.
//   새 컬렉션이면 비워 두고 name에 컬렉션 이름을 씁니다.
// - en: 영어 홈에 보이는 axis, name, topics. 주제를 바꾸면 en도 같이 바꿉니다.
// - 날짜나 완료 시점은 적지 않습니다. 보류한 주제(ROADMAP의 `보류`)도 넣지 않습니다.
// - 목록이 비면 홈(src/content/docs/index.mdx, en/index.mdx)의 "다음에 쓸 글" 절과 UpcomingTopics import를 뺍니다.
//   주제를 다시 넣을 때 그 절을 되살립니다.
export const upcomingTopics = [
  {
    "area": "security",
    "collection": "security-detection",
    "axis": "SIEM · 보안 관제",
    "topics": [
      "정상 로그인인데 어떻게 계정 탈취를 의심할 수 있을까?"
    ],
    "en": {
      "axis": "SIEM · Security operations",
      "topics": [
        "What can a successful sign-in tell you about account takeover?"
      ]
    }
  }
];
