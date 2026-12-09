# 네이버 블로그 발행 절차 (careermizing)

- 글쓰기: `https://blog.naver.com/careermizing/postwrite`
- 수정: `https://blog.naver.com/PostUpdateForm.naver?blogId=careermizing&logNo=<logNo>`
- 로그인, 비밀번호, 승인 단계는 사용자가 직접 한다. 로그인 화면이 나오면 멈추고 요청한다.
- 아래 코드는 Playwright API 기준이다(`pw` = 네이버 에디터 탭의 page). Aside REPL, Playwright MCP, Claude Code·Codex에서 돌리는 Playwright 스크립트에 그대로 쓴다. 클릭·입력만 되는 브라우저 도구(Claude in Chrome, ChatGPT 에이전트 등)는 같은 순서를 화면 조작으로 따라 한다.
- 브라우저 도구가 없으면 맨 아래 "직접 발행"을 사용자에게 안내한다.

## 1. 열기

- "작성 중인 글이 있습니다" 창이 뜨면 이전 초안이다. 누구 것인지 모르면 사용자에게 묻는다. 떠나기 확인 창(leave page)을 accept하면 지금 초안이 사라진다.
- 본문 입력란은 `about:blank` iframe 안에 있다(`pw.frames().find(f => f.url() === 'about:blank')`).

## 2. 제목, 본문 붙여넣기

```js
await pw.locator('.se-documentTitle .se-text-paragraph').first().click();
await pw.keyboard.type(meta.title);
await pw.locator('.se-component.se-text .se-text-paragraph').last().click();
const inFrame = pw.frames().find(f => f.url() === 'about:blank');
await inFrame.evaluate((h) => {
  const t = document.activeElement || document.body;
  const dt = new DataTransfer();
  dt.setData('text/html', h); dt.setData('text/plain', h.replace(/<[^>]+>/g, '\n'));
  t.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }));
}, pasteHtml);
```
- 확인된 변환(2026-12-09): p, b, ul, ol, blockquote(인용구 컴포넌트), hr(구분선), a 링크, table(표 컴포넌트 se-table), `span style="font-size:24px;color:#10205C"`(크기·색 유지).
- 붙여넣기가 무시되면(dispatchEvent가 true 반환, 컴포넌트 변화 없음) "작성 중인 글" 창을 닫은 직후인 경우가 많다. 탭을 닫고 새로 열어 다시 한다.
- 외부 이미지 `<img src>`는 "존재하지 않는 이미지"가 된다. 이미지는 반드시 파일로 업로드한다.
- URL만 있는 줄을 붙이면 글 끝에 OG 링크 카드가 생긴다. 생기면 지운다.

## 3. 이미지 넣기 (썸네일 → 본문 이미지 → CTA 순서)

처음 올린 이미지가 대표(썸네일)가 된다. 그래서 `[[THUMBNAIL]]`을 가장 먼저 채운다.
```js
async function placeImage(marker, file) {
  await pw.locator('.se-text-paragraph', { hasText: marker }).first().click();
  await pw.keyboard.press('End');
  for (let i = 0; i < marker.length; i++) await pw.keyboard.press('Backspace');
  const [fc] = await Promise.all([pw.waitForEvent('filechooser'), pw.getByRole('button', { name: '사진 추가' }).click()]);
  await fc.setFiles(file);
  // 업로드 완료 대기: .se-component.se-image img 의 src가 pstatic으로 바뀔 때까지
}
await placeImage('[[THUMBNAIL]]', thumbPng);
await placeImage('[[CTA_IMAGE]]', '<SK>/assets/cm_post_cta_886x260.png');
```
- 파일 경로는 브라우저 도구가 읽을 수 있는 곳이어야 한다(예: Aside는 세션 폴더). 필요하면 그쪽으로 복사한다.
- 대표가 썸네일에 붙었는지 확인한다(`.se-component.se-image` 첫 번째에 "대표"). 아니면 썸네일 이미지의 "대표" 버튼을 누른다.

CTA 이미지 링크:
```js
await pw.locator('.se-component.se-image').last().click({ position: { x: 200, y: 80 } });
await pw.getByRole('button', { name: '링크 입력 열기' }).click();
await pw.getByRole('textbox', { name: 'URL을 입력하세요.' }).fill(meta.cta_url);
await pw.getByRole('button', { name: '링크 입력', exact: true }).click();
// 확인: 다시 '링크 입력 열기' → 입력칸 값이 cta_url인지 본 뒤 Escape
```

## 4. 발행 설정

- 상단 `발행` 버튼(`button[class*="publish_btn"]`)을 누르면 설정 레이어가 열린다.
- 카테고리: "카테고리 목록 버튼" → 카테고리 이름 클릭(산업 아티클 / 합격 후기 / 서비스 이용 후기 / 취업 준비 꿀팁). 기본값이 "게시판"이니 꼭 바꾼다.
- 공개: 전체공개. 검색허용은 켠 상태로 둔다.
- 태그: combobox "태그 입력 (최대 30개)"에 하나씩 입력하고 Enter. `#첫글` 같은 기본 태그가 있으면 Backspace로 지운다.
- 발행 시간: "현재" 또는 "예약"(날짜·시간 지정). 같은 날 여러 편이면 예약으로 간격을 둔다.
- **사용자 승인 전에는 레이어 안의 최종 `발행` 버튼을 누르지 않는다.** 확인만 할 때는 "발행 설정 닫기".

## 5. 발행 후 확인

- URL이 `PostView.naver?blogId=careermizing&logNo=...`로 바뀌면 logNo를 기록한다.
- `fetch(PostView URL)` HTML에서 확인: og:image 파일명이 썸네일인지, `utm_campaign=<값>` 링크가 2개(이미지·텍스트)인지, 제목.
- 태그는 PostView 화면의 태그 영역에서 본다(DOM 전체를 긁으면 블로그 태그 클라우드가 섞여 보인다).

## 6. 기존 글 수정 (원문 그대로 올라간 글 교체, 2026-12-09 4편 성공)

컴포넌트를 골라 지우는 방법은 안 된다(Shift+클릭 범위 선택이 컴포넌트를 넘지 못함). 전체를 지우고 새 글처럼 다시 채운다. 태그·카테고리는 발행 레이어에 있어 그대로 남는다.
1. 글마다 **새 탭**으로 수정 URL을 연다(같은 탭에서 goto하면 입력 iframe이 깨져 "Frame isolated world is not ready"가 난다). 1.5초 기다린다.
2. 본문 텍스트 문단을 클릭 → `Meta+A` → `Backspace`. 컴포넌트가 제목+빈 문단 2개만 남았는지 확인한다. 아니면 1.5초 뒤 다시 한다.
3. **남은 빈 문단의 서식을 먼저 초기화한다.** 지운 뒤 남는 빈 문단은 원래 첫 문단 서식(예: 19px 굵게)을 물려받고, 붙여넣은 본문 전체가 그 서식이 된다(2026-12-09 두 편에서 발생).
   - 빈 문단 클릭 → "글자 크기 변경" → 15 → `가` 입력 → `<b>가</b>`면 Shift+←, Meta+B → End
   - 그 자리에서 전체용 paste.html(`--edit` 없이, 썸네일·CTA 자리 포함)을 붙인다 → 첫 문단 Home, Delete로 `가` 삭제
   - 확인: 본문 span이 se-fs15(굵게는 의도한 곳만)인지 센다. 발행 후 PostView에서 `se-fs-fs19`가 소제목 수만큼만 있는지 본다.
4. `[[THUMBNAIL]]`에 기존 썸네일 파일을 먼저 올리고(대표 확인), `[[CTA_IMAGE]]`에 CTA 이미지를 올린 뒤 링크를 넣는다.
5. 제목 칸 클릭 → `Meta+A` → 새 제목 입력.
   - **제목 커버형 글**(`se-documentTitle-cover-image`, 제목 뒤에 대표 이미지가 깔린 글): 본문에 썸네일을 넣지 않는다. `[[THUMBNAIL]]` 글자만 지우고, 제목 영역 클릭 → 툴바 "교체"로 커버 이미지를 새 썸네일로 바꾼다(대표 유지).
   - 기존 글 본문에 다른 이미지(서비스 화면 캡처 등)가 있으면 postfiles 주소에서 `?type=w2`로 내려받아(Referer: https://blog.naver.com/) 같은 위치의 `[[IMAGE n]]`에 다시 올린다.
   - 기존 글에 인블로그용 링크(`utm_source=blog`, 인블로그 글 링크)가 있으면 버리고 네이버용 CTA로 바꾼다.
6. 발행 레이어에서 카테고리를 확인한다(innerText에 공백·zero-width 문자가 섞이니 `/[\s\u200b]/g` 제거 후 비교). 그다음 발행하고 5번 확인을 한다.

## 썸네일 (Figma)

- 파일 `mpQ8gTeRNSLykMeoeIs12V` ([CM] Naver_blog), 페이지 "블로그 섬네일"(node 3:55). 예시 프레임 3:101("블로그 / AI 자소서 첨삭 서비스 비교 2026"), 1200x675, Noto Sans KR.
- Figma 탭에서 `page.evaluate`로 `figma` 플러그인 API를 쓸 수 있다(편집 권한이 있는 로그인 상태). Figma MCP 등 다른 도구로도 같은 작업(프레임 복제 → 문구·색 변경 → 2배 PNG)을 하면 된다.
```js
await figma.loadFontAsync({ family: 'Noto Sans KR', style: 'Black' });
await figma.loadFontAsync({ family: 'Noto Sans KR', style: 'Medium' });
const src = await figma.getNodeByIdAsync('3:101');
const fr = src.clone(); src.parent.appendChild(fr); fr.name = '블로그 / <글 제목>';
const t = fr.findOne(n => n.name === 'title'), sb = fr.findOne(n => n.name === 'subtitle'), ct = fr.findOne(n => n.name === 'content');
t.characters = line1 + '\n' + before + hl + after;          // 2줄
t.setRangeFills(0, t.characters.length, [{ type: 'SOLID', color: { r: 0x1a/255, g: 0x25/255, b: 0x3e/255 } }]);
// 강조 구절만 #2c4fa0
sb.characters = subCopy;                                      // 서브카피 1줄 (· 로 키워드 나열)
ct.x = Math.round((1200 - ct.width) / 2); ct.y = Math.round((675 - ct.height) / 2);
const png = await fr.exportAsync({ format: 'PNG', constraint: { type: 'SCALE', value: 2 } }); // 2400x1350
```
- 프레임은 예시 오른쪽에 1339px 간격으로 놓는다. 만든 PNG는 사용자가 받을 수 있는 결과 폴더(Aside는 세션 artifacts) `naver_thumbnails/`에 저장한다.
- 합격 후기 썸네일은 사용자 지시 없이 바꾸지 않는다.

## 직접 발행 (브라우저 도구가 없는 환경: claude.ai, ChatGPT 대화 등)

사용자에게 건넬 것: `paste.html`(또는 미리보기), 제목, 태그 6개, 카테고리, CTA URL, 썸네일(또는 썸네일 문구), `assets/cm_post_cta_886x260.png`.

안내할 순서:
1. `paste.html`을 브라우저로 열고 전체 선택(Cmd/Ctrl+A)한 뒤 복사한다. 소스 코드가 아니라 화면에 보이는 글을 복사해야 표·굵기·링크가 유지된다.
2. 네이버 글쓰기(새 글) 또는 수정 화면(기존 글)을 연다. 기존 글이면 본문을 전부 지우고, 남은 빈 문단을 글자 크기 15에 굵기 해제로 맞춘 뒤 붙인다(6번의 3).
3. 제목을 입력하고 본문에 붙여넣는다.
4. `[[THUMBNAIL]]` 글자를 지우고 그 자리에 썸네일을 **가장 먼저** 올린다(대표 이미지 확인). 본문 이미지가 있으면 `[[IMAGE n]]` 자리에 올린다.
5. `[[CTA_IMAGE]]` 자리에 CTA 이미지를 올리고, 이미지를 눌러 링크에 CTA URL을 넣는다.
6. 글 끝에 링크 카드가 생기면 지운다(URL만 있는 줄 때문에 생긴다).
7. 발행 버튼을 누르고 설정한다. 카테고리를 기본값 "게시판"에서 바꾸고, 태그 6개를 넣고, 전체공개로 둔다. 필요하면 예약한 뒤 발행한다.
8. 발행된 글 주소(logNo)를 받아 ledger 한 줄을 만든다.
