---
name: "inblog-to-naver"
description: "커리어마이징 인블로그(blog.careermizing.com) 글을 네이버 블로그(careermizing)에 올릴 수 있게 재구성한다. 인블로그에 먼저 발행된 글이라 네이버에서 복사본(유사문서)으로 판정되지 않도록 제목·도입부를 워싱하고 본문 구성과 문장을 30~50% 이상 바꾼 뒤, 변형률을 수치로 검사하고, 썸네일·CTA·태그를 붙여 발행 직전까지 준비한다. '인블로그 글 네이버로', '네이버용으로 재구성', '블로그 글 워싱', '복사본 판정 피하게', '인블로그 → 네이버 이전' 요청에 사용."
---

# 인블로그 → 네이버 재구성

흐름: **① 원문 가져오기 → ② 재작성(워싱) → ③ 변형률 검사 → ④ 붙여넣기 HTML·썸네일 → ⑤ 사용자 확인 → ⑥ 발행·기록**

`SK` = 이 SKILL.md가 있는 폴더. 작업 파일은 쓸 수 있는 작업 폴더(세션 임시 폴더, 현재 작업 디렉터리 등) 아래 `<slug>/`에 둔다. 이 스킬은 Agent Skills 표준 형식이라 Aside, Claude(Claude Code, claude.ai), ChatGPT·Codex에서 같은 파일로 쓴다.

## 0. 환경 확인 (먼저)

지금 쓸 수 있는 도구를 보고 단계별로 할 수 있는 범위를 정한다. 안 되는 단계는 건너뛰지 말고 사용자에게 넘길 것을 분명히 말한다.

| 도구 | 되면 | 안 되면 |
|---|---|---|
| 파이썬 실행(`python3`, 표준 라이브러리만 씀) | ①③④ 스크립트 실행 | 스크립트 로직대로 직접 비교·작성하고 "수치 검사 못 함"이라고 알린다 |
| 인터넷 접속 | ① URL로 원문 가져오기 | 사용자에게 글 본문(또는 HTML)을 붙여 달라고 해서 `--from-html`/직접 `source.md`로 만든다 |
| 브라우저 조작(Aside, Claude in Chrome, Playwright MCP, ChatGPT 에이전트 등) | ⑥ 네이버 에디터 작업, 썸네일(Figma) | ④까지 만들고 `paste.html`·제목·태그·카테고리·이미지 파일을 건네며 `references/naver-publish.md`의 "직접 발행" 순서를 안내한다 |
| 파일 저장 유지 | `ledger.json` 갱신 | 추가할 ledger 한 줄을 사용자에게 보여 준다 |

로그인, 비밀번호, 본인 인증은 어느 환경이든 사용자가 직접 한다.

## ① 원문 가져오기

- 무엇을 옮길지 정해지지 않았으면 목록부터 본다. `네이버 이전` 열이 `-`인 글만 후보다.
  ```bash
  python3 $SK/scripts/fetch_inblog.py --list > posts.tsv   # 카테고리 / 발행일 / 네이버 이전 여부 / 제목 / URL
  ```
- 발행된 글: `python3 $SK/scripts/fetch_inblog.py "<URL 또는 slug>" --out <폴더>` → `source.json`, `source.md`
- 초안(미발행) 글: 인블로그 대시보드(inblog.ai/ko/dashboard/careermizing, 로그인 필요) → 게시글 관리 → 글 클릭 → "게시글 편집"(`/ko/dashboard/careermizing/<postId>`)을 열고, `.ProseMirror`의 outerHTML을 파일로 저장해 `--from-html editor.html --title "..." --category <slug>`로 넣는다. 인블로그 에디터는 **읽기만** 한다(자동저장되므로 입력 금지, "발행 취소" 버튼 누르지 않기).
- 출력된 `flags`를 먼저 본다.
  - 외부 블로그 링크, "○○님께서 남겨주신", 출처 표기: 남의 네이버/티스토리 글을 다시 올린 후기일 수 있다. 원 글을 검색해 보고 다른 블로그에 원문이 있으면 **옮기지 않는다**(서비스 이용 후기 15편 중 14편이 이런 경우였다).
  - 만료형 이미지(kakaocdn, notion): 본문 이미지는 옮길 수 없다. 사용자에게 원본 파일을 받거나 이미지 없이 진행한다고 알린다.

카테고리 대응: `article`→산업 아티클, `review`→합격 후기, `커리어마이징-이용-후기`→서비스 이용 후기, `취업-준비-꿀팁`→취업 준비 꿀팁.

## ② 재작성

`references/rewrite-guide.md`를 읽고 `naver.md`를 쓴다(첫 줄 `# 제목`). 핵심만:
- 제목: 원문과 다른 문장으로 새로 쓴다. 검색 키워드를 앞에 두고 25~35자로 쓴다.
- 도입부(첫 소제목 전까지): 원문 문장을 쓰지 않고 새로 쓴다.
- 본문: 구성 변경 2가지 이상 + 문장 30~50% 이상 변형 + 네이버용 추가(FAQ·체크리스트 등)를 넣는다. 말투는 해요체가 기본이고, 후기 당사자 말투는 유지한다.
- 수치·날짜·회사명·직무명·인용·후기 내용은 바꾸지 않는다. 원문에 없는 수치나 혜택을 지어내지 않는다.
- 예시: `references/example/source.md` → `references/example/naver.md` (문장 변형률 62%, PASS)

## ③ 변형률 검사

```bash
python3 $SK/scripts/check_overlap.py source.md naver.md
```
- 6개 항목(제목, 도입부, 본문 변형률 30% 이상, 통문장 10% 이하, 60자 연속 일치 0, 소제목 동일 30% 이하)이 모두 OK여야 다음 단계로 간다.
- FAIL이면 출력된 "같은 문장/연속 일치"부터 고쳐 다시 돌린다. 수치는 대리 지표다(네이버 판정 로직은 공개되지 않음). 사용자에게 보고할 때도 그렇게 말한다.

## ④ 붙여넣기 HTML, 썸네일

```bash
python3 $SK/scripts/build_naver_html.py naver.md --campaign <utm_campaign> --out-dir out [--disclosure "대가성 문구"]
```
- `utm_campaign`: 영문 소문자 snake_case로 주제를 짧게 쓴다(예: `interview_prep_order`). `ledger.json`에 이미 있는 값은 쓰지 않는다.
- 결과: `out/paste.html`(맨 앞 `[[THUMBNAIL]]`, 끝에 CTA 문구 + `[[CTA_IMAGE]]` + "커리어마이징 무료로 시작하기 →" 링크), `out/meta.json`(제목, CTA URL)
- 합격 후기(이벤트 보상 후기)는 `--disclosure`로 대가성 문구를 반드시 넣는다. 보상 내용을 모르면 사용자에게 묻고, 그 전에는 발행하지 않는다.
- 썸네일: Figma 템플릿으로 만든다(`references/naver-publish.md`의 "썸네일"). 제목 2줄 + 강조 구절 + 서브카피 1줄. Figma를 조작할 수 없으면 제목 2줄·강조 구절·서브카피 문구만 정해 사용자에게 건넨다.
- 태그 6개: 메인 키워드 → 세부 키워드 3~4개 → `커리어마이징`.

## ⑤ 사용자 확인 (발행 전 필수)

사용자에게 한 번에 보여 준다: 새 제목, 도입부, 검사 결과 6줄, 태그, 카테고리, CTA URL, 썸네일 이미지, 대가성 문구 여부. 승인 없이 발행하지 않는다. 승인 범위가 정해진 루틴 실행이면 그 범위 안에서만 발행한다.

## ⑥ 발행·기록

- 에디터 작업은 `references/naver-publish.md`를 따른다(붙여넣기 → 썸네일 먼저 업로드 → CTA 이미지·링크 → 카테고리·태그 → 발행 또는 예약).
- 발행 후 PostView에서 제목, 대표 이미지(og:image), CTA 링크, 태그를 확인한다.
- `ledger.json`에 한 줄 추가한다: `inblog_url, blog, logNo, category, utm_campaign, date, washed: true`. 파일을 저장할 수 없는 환경이면 그 줄을 사용자에게 보여 준다.
- 같은 날 여러 편을 한꺼번에 몰아서 올리지 않는다. 예약 발행으로 시간 간격을 둔다.

## 블로그 글 전체 점검

네이버 블로그 글 목록: `https://blog.naver.com/PostTitleListAsync.naver?blogId=careermizing&currentPage=1&countPerPage=30` (JSON, 제목은 URL 인코딩). 각 글 본문을 인블로그 원문과 `check_overlap.py`로 비교해 FAIL인 글만 워싱한다. 위젯 이미지 보관용 비공개 글(224508928499)은 건드리지 않는다.

## 이미 원문 그대로 올라간 글

`ledger.json`에서 `washed: false`인 글은 ②~④를 거친 뒤 **수정**(PostUpdateForm)으로 교체한다. 지우고 새로 올리지 않는다. 썸네일 파일·CTA·태그·카테고리는 그대로 유지한다. 방법은 `references/naver-publish.md`의 "기존 글 수정"을 따른다.
