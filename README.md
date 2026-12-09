# inblog-to-naver

커리어마이징 인블로그(blog.careermizing.com) 글을 네이버 블로그(blog.naver.com/careermizing)에 **복사본(유사문서) 판정 없이** 올리기 위한 AI 에이전트 스킬입니다. [Agent Skills 표준](https://agentskills.io/specification)(SKILL.md) 형식이라 **Aside, Claude(Claude Code·claude.ai), ChatGPT·Codex**에서 같은 폴더를 그대로 씁니다.

인블로그에 먼저 발행된 글을 그대로 옮기면 네이버에서 복사본으로 판정될 수 있습니다. 이 스킬은 제목·도입부를 새로 쓰고 본문 구성과 문장을 30~50% 이상 바꾼 뒤, 변형률을 수치로 검사하고, 썸네일·CTA·태그까지 붙여 발행 직전까지 준비합니다.

## 흐름

```mermaid
flowchart LR
  A["① 원문 가져오기"] --> B["② 재작성(워싱)"] --> C["③ 변형률 검사"] --> D["④ 붙여넣기 HTML·썸네일"] --> E["⑤ 사용자 확인"] --> F["⑥ 발행·기록"]
```

| 단계 | 하는 일 | 도구 |
|---|---|---|
| ① | 발행 글은 URL로, 초안은 인블로그 에디터 HTML로 본문 추출. 남의 블로그 후기 재게시·만료 이미지 경고 | `scripts/fetch_inblog.py` |
| ② | 제목·도입부 새로 쓰기, 구성 2가지 이상 변경, 문장 30~50% 이상 변형, FAQ·체크리스트 추가 | `references/rewrite-guide.md` |
| ③ | 제목·도입부·문장 변형률·통문장·연속 일치·소제목 6개 항목 PASS/FAIL | `scripts/check_overlap.py` |
| ④ | 스마트에디터 붙여넣기용 HTML(표 포함), 썸네일·CTA 자리, UTM 링크 | `scripts/build_naver_html.py` |
| ⑤ | 제목·검사 결과·태그·썸네일을 보여 주고 승인 받기 | - |
| ⑥ | 에디터 붙여넣기, 이미지 업로드, 카테고리·태그, 발행(또는 수정 발행), 기록 | `references/naver-publish.md`, `ledger.json` |

## 설치

저장소 폴더를 각 도구의 스킬 폴더에 그대로 둡니다. 폴더 이름은 `inblog-to-naver`를 유지합니다(SKILL.md의 `name`과 같아야 함).

| 도구 | 넣는 곳 |
|---|---|
| Aside | `~/.aside/u/0/skills/user/inblog-to-naver` |
| Claude Code | `~/.claude/skills/inblog-to-naver` (프로젝트용은 `.claude/skills/`) |
| Codex (CLI·IDE·ChatGPT 데스크톱 앱) | `~/.agents/skills/inblog-to-naver` (프로젝트용은 `.agents/skills/`) |
| claude.ai (웹·앱) | 설정 → Capabilities → Skills → zip 업로드 |
| ChatGPT | Skills → Add → Upload from your computer → zip 업로드 |

```bash
# 폴더에 두는 도구 (아래 중 하나)
git clone https://github.com/jmdowith-hub/inblog-to-naver.git ~/.aside/u/0/skills/user/inblog-to-naver
git clone https://github.com/jmdowith-hub/inblog-to-naver.git ~/.claude/skills/inblog-to-naver
git clone https://github.com/jmdowith-hub/inblog-to-naver.git ~/.agents/skills/inblog-to-naver

# 업로드하는 도구(claude.ai, ChatGPT)용 zip
git clone https://github.com/jmdowith-hub/inblog-to-naver.git && zip -r inblog-to-naver.zip inblog-to-naver -x '*/.git/*'
```

### 환경별로 되는 범위

| 환경 | ①~④ 원문·워싱·검사·HTML | ⑥ 네이버 발행 |
|---|---|---|
| Aside | 됨 | 자동(브라우저 조작) |
| Claude Code, Codex | 됨 | 브라우저 도구(Claude in Chrome, Playwright MCP 등)를 붙이면 자동, 없으면 직접 |
| claude.ai, ChatGPT 대화 | 됨(코드 실행 기능 사용). 인터넷이 막히면 글 본문을 붙여 넣기 | 직접(`references/naver-publish.md`의 "직접 발행") |

로그인·인증은 어느 환경이든 사용자가 직접 합니다.

## 빠른 사용

```bash
SK=<스킬 폴더>   # 예: ~/.claude/skills/inblog-to-naver

# 발행된 인블로그 글 목록(네이버 이전 여부 포함)
python3 $SK/scripts/fetch_inblog.py --list > posts.tsv

# 원문 가져오기
python3 $SK/scripts/fetch_inblog.py "<인블로그 글 URL 또는 slug>" --out work/

# (naver.md 작성 후) 변형률 검사
python3 $SK/scripts/check_overlap.py work/source.md work/naver.md

# 붙여넣기 HTML 만들기
python3 $SK/scripts/build_naver_html.py work/naver.md --campaign <utm_campaign> --out-dir work/full
```

어느 도구에서든 "인블로그 글 네이버용으로 재구성해줘", "네이버 블로그 글 워싱해줘"처럼 요청하면 이 스킬을 씁니다. 직접 부르려면 Claude Code는 `/inblog-to-naver`, Codex는 `$inblog-to-naver`, ChatGPT는 `@`로 고릅니다.

## 검사 기준 (`check_overlap.py`)

| 항목 | 통과 기준 |
|---|---|
| 제목 | 글자 2-gram 유사도 < 0.5, 원문 제목과 10자 이상 같은 구절 없음 |
| 도입부 | 첫 300자의 원문 재사용 ≤ 25% |
| 본문 | 문장 변형률 ≥ 30% 그리고 전체 변형률 ≥ 30% |
| 통문장 | 원문과 똑같은 문장(20자 이상) ≤ 10% |
| 연속 일치 | 원문과 60자 이상 연속으로 같은 구간 0곳 |
| 소제목 | 원문과 똑같은 소제목 ≤ 30% |

참고: 어미만 바꾸면 문장 변형률 5% 안팎, 문장과 구성을 함께 바꾸면 50~60%입니다. 네이버 판정 로직은 공개되지 않아서 이 수치는 대리 지표입니다.

## 폴더

```
SKILL.md                     에이전트가 읽는 작업 지침(Aside·Claude·ChatGPT 공통)
ledger.json                  네이버로 옮긴 글 기록(블로그, logNo, utm_campaign, 워싱 여부)
scripts/fetch_inblog.py      원문 추출·목록
scripts/check_overlap.py     변형률 검사
scripts/build_naver_html.py  붙여넣기 HTML 생성(표·이미지 자리·CTA)
references/rewrite-guide.md  재작성 규칙(제목·도입부·구성·문장·추가 내용·카테고리별 주의)
references/naver-publish.md  스마트에디터 작업 절차(붙여넣기, 이미지, 수정 발행, 썸네일)
references/example/          원문 → 네이버용 예시 1편
assets/cm_post_cta_886x260.png  글 하단 CTA 이미지
```

## 원칙

- 수치·날짜·회사명·후기 내용은 바꾸지 않고, 원문에 없는 수치나 혜택을 만들지 않습니다.
- 다른 사람 블로그 후기를 옮겨 온 글은 옮기지 않습니다.
- 이벤트 보상이 있는 합격 후기는 대가성 문구를 넣습니다.
- 발행은 사용자 승인 후에만 합니다.
