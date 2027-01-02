/* Part 1 (9 Slides) — Ch.01 기초·뷰어 & Ch.02 기하·ROI */
(function () {
  const { title, card, abbr, diagramCard, partDividerSlide, vizLayout, codeNavSlide, branchSvg } = UI;

  DECK.slide({
    id: 'p1-intro',
    part: 'p1',
    chap: 'Part 1 인트로',
    theme: 'ink',
    dots: true,
    title: 'Part 1 · 기초·뷰어 & 기하·ROI (Ch.01~02)',
    notes: 'Part 1에서는 OpenCV 이미지 배열 구조, Head/Headless 이중 뷰어 전환, 그리고 보간법·Affine·Homography 기하 변환을 다룹니다.',
    build(el, A) {
      partDividerSlide(el, A, {
        kicker: 'PART 1 · CH.01 ~ CH.02',
        heading: '기초·이중 뷰어 &amp; <span class="hl">기하·ROI 변환</span>',
        badge: '2 Chapters · 9 Slides',
        badgeBg: 'rgba(47,107,255,.22)',
        badgeFg: '#9DBBFF',
        diagramTitle: 'Part 1 처리 흐름',
        steps: [
          { badge: '01', title: '이미지 로드', sub: 'imread · shape · dtype', tone: 'slate' },
          { badge: '02', title: 'BGR ↔ RGB', sub: '채널 분리 · 슬라이싱', tone: 'blue' },
          { badge: '03', title: 'VIEW_MODE 분기', sub: 'auto / head / headless', tone: 'teal' },
          { badge: '04', title: 'Resize · 회전', sub: '보간법 · 반전 · 크롭', tone: 'amber' },
          { badge: '05', title: 'Affine · 원근', sub: '3점 / 4점 Homography', tone: 'violet' },
          { badge: '06', title: '배치 ROI 출력', sub: '정면 보정 · 자동 크롭', tone: 'green' },
        ],
        tableTitle: 'Part 1 포함 챕터',
        rows: [
          ['Ch.01', '기초·뷰어', 'imread/BGR/RGB, Head·Headless 뷰어, 한글 오버레이', 'chapters/ch01_basics_and_viewer'],
          ['Ch.02', '기하·ROI', 'Resize 보간법, Affine, 4점 Homography 계기판 보정', 'chapters/ch02_geometry_and_roi'],
        ],
        highlights: [
          ['환경 안전성', 'VIEW_MODE=auto|head|headless 어댑터로 GUI 창 유무와 무관하게 동일 코드 실행'],
          ['실무 핵심', '기울어진 계기판·문서를 4점 Homography로 정면 보정한 뒤 JSON 템플릿으로 일괄 ROI 크롭'],
        ],
        callout: '어느 환경에서나 깨지지 않는 뷰어를 설계하고, 기울어진 사진을 정면으로 펴는 원리는?',
        abbr: [['BGR', 'Blue-Green-Red'], ['ROI', 'Region of Interest'], ['GUI', 'Graphical User Interface']],
      });
    },
  });

  // =========================================================================
  // Ch.01: 기초 & Head/Headless 뷰어 (4 Slides)
  // =========================================================================
  DECK.slide({
    id: 'ch01-concept',
    part: 'p1',
    chap: 'Ch.01 개념 & 도식 (1/4)',
    theme: 'white',
    title: 'Ch.01 · imread 숫자 격자(H×W×C)와 BGR/RGB·한글 렌더링',
    notes: 'OpenCV는 BGR uint8 배열로 이미지를 읽고, 기본 putText는 한글이 깨지므로 Pillow 폰트 오버레이를 사용한다는 점을 강조합니다.',
    build(el, A) {
      const T = title(el, 'PART 1 · CH.01 BASICS & VIEWER', 'OpenCV <span class="hb">숫자 격자(H×W×C)</span>와 BGR·한글 오버레이', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const svgCard = card(el, { x: 100, y: 205, w: 940, h: 615, pad: 24 });
      svgCard.innerHTML = `<div class="h4" style="margin-bottom:10px">cv2.imread() 배열 구조와 BGR ↔ RGB 변환</div>
        <div class="svg-diagram-wrap" style="height:520px">
          <svg viewBox="0 0 860 440" role="img" aria-label="HWC 3채널 숫자 격자와 BGR 대 RGB 순서 및 한글 텍스트 렌더링 비교">
            <rect x="20" y="20" width="385" height="400" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="212" y="54" text-anchor="middle" font-size="20" font-weight="800" fill="#0F1B3D">shape = (H, W, 3) · uint8</text>
            <rect x="135" y="88" width="210" height="160" rx="10" fill="#FEE2E2" stroke="#EF4444" stroke-width="2.4"/>
            <text x="240" y="114" text-anchor="middle" font-size="16" font-weight="700" fill="#B91C1C">Ch 2 · Red</text>
            <rect x="98" y="128" width="210" height="160" rx="10" fill="#DCFCE7" stroke="#22C55E" stroke-width="2.4"/>
            <text x="203" y="154" text-anchor="middle" font-size="16" font-weight="700" fill="#15803D">Ch 1 · Green</text>
            <rect x="61" y="168" width="210" height="160" rx="10" fill="#DBEAFE" stroke="#2563EB" stroke-width="2.4"/>
            <text x="166" y="198" text-anchor="middle" font-size="16" font-weight="700" fill="#1D4ED8">Ch 0 · Blue</text>
            <text x="212" y="370" text-anchor="middle" font-size="15" font-weight="700" fill="#334155">슬라이싱: img[y1:y2, x1:x2]</text>
            <text x="212" y="396" text-anchor="middle" font-size="14" fill="#64748B">0(검정) ~ 255(흰색) 정수 범위</text>

            <rect x="438" y="20" width="402" height="400" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="639" y="54" text-anchor="middle" font-size="20" font-weight="800" fill="#0F1B3D">채널 순서 &amp; 한글 출력 주의</text>
            <text x="639" y="96" text-anchor="middle" font-size="15.5" font-weight="700" fill="#334155">OpenCV 기본 (BGR)</text>
            <rect x="484" y="110" width="96" height="54" rx="10" fill="#2563EB"/><text x="532" y="144" text-anchor="middle" font-size="20" font-weight="800" fill="#fff">B</text>
            <rect x="591" y="110" width="96" height="54" rx="10" fill="#16A34A"/><text x="639" y="144" text-anchor="middle" font-size="20" font-weight="800" fill="#fff">G</text>
            <rect x="698" y="110" width="96" height="54" rx="10" fill="#DC2626"/><text x="746" y="144" text-anchor="middle" font-size="20" font-weight="800" fill="#fff">R</text>
            <text x="639" y="208" text-anchor="middle" font-size="24" font-weight="800" fill="#0B8A5F">↕ bgr_to_rgb()</text>
            <text x="639" y="246" text-anchor="middle" font-size="15.5" font-weight="700" fill="#334155">Matplotlib / Pillow (RGB)</text>
            <rect x="484" y="260" width="96" height="54" rx="10" fill="#DC2626"/><text x="532" y="294" text-anchor="middle" font-size="20" font-weight="800" fill="#fff">R</text>
            <rect x="591" y="260" width="96" height="54" rx="10" fill="#16A34A"/><text x="639" y="294" text-anchor="middle" font-size="20" font-weight="800" fill="#fff">G</text>
            <rect x="698" y="260" width="96" height="54" rx="10" fill="#2563EB"/><text x="746" y="294" text-anchor="middle" font-size="20" font-weight="800" fill="#fff">B</text>
            <rect x="462" y="338" width="354" height="60" rx="10" fill="#FEF3C7" stroke="#F59E0B" stroke-width="1.6"/>
            <text x="639" y="362" text-anchor="middle" font-size="14" font-weight="700" fill="#92400E">cv2.putText()는 한글(Unicode) 미지원</text>
            <text x="639" y="384" text-anchor="middle" font-size="13.5" fill="#78350F">→ shared/grid_utils.py Pillow 폰트 사용</text>
          </svg>
        </div>`;
      A(svgCard, 'up', 0.1, { dur: 0.42 });

      const rightCard = card(el, { x: 1070, y: 205, w: 750, h: 615, pad: 26 });
      rightCard.innerHTML = `<div class="h4" style="margin-bottom:14px">Ch.01 입문 핵심 4가지</div>
        <div class="mini-card-grid" style="grid-template-columns:1fr;gap:14px">
          <div class="mini-card"><strong>1. None 반환 체크 필수</strong><span>파일 경로가 틀려도 예외 대신 <code>None</code>을 반환하므로 로드 직후 검증합니다.</span></div>
          <div class="mini-card"><strong>2. Grayscale 채널 축소</strong><span><code>(H, W, 3)</code> → <code>(H, W)</code> 2차원 배열로 바뀌어 메모리·연산량이 1/3로 줄어듭니다.</span></div>
          <div class="mini-card"><strong>3. 도형 그리기 &amp; 한글</strong><span><code>rectangle</code>, <code>circle</code>, <code>line</code>으로 표시하고 한글 라벨은 Pillow로 덧씌웁니다.</span></div>
          <div class="mini-card"><strong>4. 배치 이미지 감사</strong><span><code>batch_parts/</code> 폴더 전체의 해상도·채널·손상 여부를 JSON/표로 일괄 점검합니다.</span></div>
        </div>`;
      A(rightCard, 'up', 0.18, { dur: 0.42 });

      const kc = DECK.h('div', 'key-callout', el, `<span class="kc-badge">기억 포인트</span><span>OpenCV는 <b>BGR · uint8 · (H, W, C)</b>, Matplotlib/Pillow는 <b>RGB</b> — 이 규칙을 <code>shared/grid_utils.py</code>로 고정했습니다.</span>`);
      A(kc, 'up', 0.26, { dur: 0.4 });
    },
  });

  // ch01-table: spacious 2-col UI.branchSvg (x:100, w:780, h:690, boxH:595) comparing VIEW_MODE=auto|head|headless + table!
  DECK.slide({
    id: 'ch01-table',
    part: 'p1',
    chap: 'Ch.01 비교표 (2/4)',
    theme: 'paper',
    title: 'Ch.01 · VIEW_MODE=auto | head | headless 이중 뷰어 비교',
    notes: '로컬 GUI 창과 서버·CI·Docker 환경에서 동일 코드를 안전하게 실행하기 위한 VIEW_MODE 3분기 전략입니다.',
    build(el, A) {
      const T = title(el, 'PART 1 · CH.01 VIEW_MODE STRATEGY', '환경 충돌을 없애는 <span class="hl">VIEW_MODE=auto | head | headless</span>', { y: 46 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const diag = diagramCard(el, {
        x: 100, y: 196, w: 780, h: 690, pad: 22,
        title: 'VIEW_MODE 실행 분기 흐름',
        badge: 'auto / head / headless',
        badgeBg: '#DCE6FF',
        badgeFg: '#1E4FD0',
        boxH: 595,
        svg: branchSvg({
          source: { title: 'shared.viewer', sub: '환경 변수 VIEW_MODE', tone: 'slate' },
          branches: [
            { edge: 'auto (기본)', title: '자동 환경 감지', sub: 'DISPLAY·HighGUI 확인 후 분기', tone: 'blue' },
            { edge: 'head', title: 'GUI 창 출력', sub: 'cv2.imshow() · waitKey()', tone: 'teal' },
            { edge: 'headless', title: '파일·웹 저장', sub: 'imwrite() · Matplotlib · MJPEG', tone: 'green' },
          ],
          ariaLabel: 'VIEW_MODE auto head headless 3분기 다이어그램',
        }),
      });
      A(diag, 'up', 0.1, { dur: 0.42 });

      const right = card(el, { x: 910, y: 196, w: 910, h: 690, pad: 26 });
      right.innerHTML = `<div class="h4" style="margin-bottom:14px">뷰어 모드 3종 상세 비교표</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="VIEW_MODE 3종 비교표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">모드</th><th scope="col">필요 패키지</th><th scope="col">출력 방식</th><th scope="col">권장 환경</th></tr></thead>
            <tbody>
              <tr><th scope="row"><code>auto</code></th><td>설치된 환경 자동 진단</td><td>GUI 가능 시 창, 불가 시 파일 저장</td><td>기본 실습·노트북</td></tr>
              <tr><th scope="row"><code>head</code></th><td><code>opencv-python</code></td><td><code>cv2.imshow()</code> + <code>waitKey()</code></td><td>로컬 PC · X11/WSLg</td></tr>
              <tr><th scope="row"><code>headless</code></th><td><code>opencv-python-headless</code></td><td><code>cv2.imwrite()</code> · Matplotlib · MJPEG</td><td>Docker · CI · 서버</td></tr>
            </tbody>
          </table>
        </div>
        <div class="mini-card-grid" style="grid-template-columns:1fr;gap:14px;margin-top:20px">
          <div class="mini-card"><strong>혼재 설치 진단 (L2_01_env_and_viewer_diag)</strong><span><code>opencv-python</code>과 <code>opencv-python-headless</code>가 동시에 설치되어 있으면 경고를 출력하고 제거 명령을 안내합니다.</span></div>
          <div class="mini-card"><strong>안전 종료 습관</strong><span><code>head</code> 모드에서는 <code>waitKey()</code>와 <code>destroyAllWindows()</code>가 누락되면 창이 응답 없음 상태로 멈춥니다.</span></div>
        </div>`;
      A(right, 'up', 0.18, { dur: 0.42 });

      abbr(el, [['HighGUI', 'OpenCV High-level GUI Module'], ['X11', 'X Window System']]);
    },
  });

  DECK.slide({
    id: 'ch01-viz',
    part: 'p1',
    chap: 'Ch.01 시각화 (3/4)',
    theme: 'white',
    title: 'Ch.01 · 시각화 대시보드 (기초·이중 뷰어)',
    notes: '다크 테마 SVG 대시보드에서 H×W×C 지표와 VIEW_MODE 흐름을 한눈에 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 1 · CH.01 VISUAL DASHBOARD',
        heading: 'Ch.01 <span class="hb">기초·이중 뷰어</span> 시각화 대시보드',
        href: 'viz/ch01_basics_and_viewer.html',
        iframeTitle: 'Ch.01 기초와 이중 뷰어 시각화 대시보드',
        leftTitle: '관찰 포인트',
        bullets: [
          '<b>배열 차원</b>: 컬러는 <code>(H, W, 3)</code>, Gray는 <code>(H, W)</code> 2차원입니다.',
          '<b>채널 순서</b>: <code>cv2.imread()</code>는 BGR이므로 Matplotlib 출력 전 변환이 필요합니다.',
          '<b>이중 뷰어</b>: 동일 코드가 로컬(<code>head</code>)과 CI/Docker(<code>headless</code>)에서 모두 동작합니다.',
        ],
        note: '<code>opencv-python</code>과 <code>opencv-python-headless</code>는 같은 <code>cv2</code> 네임스페이스를 덮어쓰므로 반드시 하나만 설치하세요.',
        links: [['doc', 'Ch.01 교안', 'docs/ch01_basics_and_viewer.md']],
      });
    },
  });

  DECK.slide({
    id: 'ch01-code',
    part: 'p1',
    chap: 'Ch.01 코드 허브 (4/4)',
    theme: 'paper',
    title: 'Ch.01 · GitHub 실습 코드 & 노트북 바로가기',
    notes: 'Ch.01의 L1_intro 5쌍과 L2_practice 2개 파일 링크를 제공합니다.',
    build(el, A) {
      codeNavSlide(el, A, {
        kicker: 'PART 1 · CH.01 CODE HUB',
        heading: 'Ch.01 기초·뷰어 <span class="hl">GitHub 코드 바로가기</span>',
        docPath: 'docs/ch01_basics_and_viewer.md',
        readmePath: 'chapters/ch01_basics_and_viewer/README.md',
        vizHref: 'viz/ch01_basics_and_viewer.html',
        flowSteps: [
          { badge: 'L1-01', title: 'imread·shape', tone: 'blue' },
          { badge: 'L1-02', title: 'BGR·Gray·슬라이싱', tone: 'blue' },
          { badge: 'L1-03~04', title: 'head vs headless', tone: 'teal' },
          { badge: 'L1-05', title: '도형·한글 텍스트', tone: 'amber' },
          { badge: 'L2-01~02', title: '진단·배치 감사', tone: 'green' },
        ],
        files: [
          { level: 'L1_intro', title: 'L1_01_imread_shape_dtype', desc: '이미지 로드, None 검증, shape/dtype 출력', output: '콘솔 리포트', links: [['ipynb', '.ipynb', 'chapters/ch01_basics_and_viewer/L1_intro/L1_01_imread_shape_dtype.ipynb'], ['py', '.py', 'chapters/ch01_basics_and_viewer/L1_intro/L1_01_imread_shape_dtype.py']] },
          { level: 'L1_intro', title: 'L1_02_bgr_rgb_gray_slicing', desc: 'BGR↔RGB 변환, Grayscale, ROI 배열 슬라이싱', output: '비교 PNG', links: [['ipynb', '.ipynb', 'chapters/ch01_basics_and_viewer/L1_intro/L1_02_bgr_rgb_gray_slicing.ipynb'], ['py', '.py', 'chapters/ch01_basics_and_viewer/L1_intro/L1_02_bgr_rgb_gray_slicing.py']] },
          { level: 'L1_intro', title: 'L1_03_imshow_head_window', desc: 'Head 모드 GUI 창 표시 및 waitKey/종료 처리', output: 'imshow 창/폴백', links: [['ipynb', '.ipynb', 'chapters/ch01_basics_and_viewer/L1_intro/L1_03_imshow_head_window.ipynb'], ['py', '.py', 'chapters/ch01_basics_and_viewer/L1_intro/L1_03_imshow_head_window.py']] },
          { level: 'L1_intro', title: 'L1_04_headless_imwrite_matplotlib', desc: 'Headless 파일 저장 및 Matplotlib 서브플롯 출력', output: 'outputs/ PNG', links: [['ipynb', '.ipynb', 'chapters/ch01_basics_and_viewer/L1_intro/L1_04_headless_imwrite_matplotlib.ipynb'], ['py', '.py', 'chapters/ch01_basics_and_viewer/L1_intro/L1_04_headless_imwrite_matplotlib.py']] },
          { level: 'L1_intro', title: 'L1_05_draw_shapes_korean_text', desc: '기본 도형 그리기 + Pillow 한글 텍스트 오버레이', output: '오버레이 PNG', links: [['ipynb', '.ipynb', 'chapters/ch01_basics_and_viewer/L1_intro/L1_05_draw_shapes_korean_text.ipynb'], ['py', '.py', 'chapters/ch01_basics_and_viewer/L1_intro/L1_05_draw_shapes_korean_text.py']] },
          { level: 'L2_practice', title: 'L2_01_env_and_viewer_diag', desc: 'OpenCV 패키지 혼재 설치·HighGUI 백엔드 자동 진단', output: '진단 JSON', links: [['py', '.py', 'chapters/ch01_basics_and_viewer/L2_practice/L2_01_env_and_viewer_diag.py']] },
          { level: 'L2_practice', title: 'L2_02_batch_image_audit', desc: '폴더 전체 이미지 해상도·채널·무결성 일괄 감사', output: 'audit_report.json', links: [['py', '.py', 'chapters/ch01_basics_and_viewer/L2_practice/L2_02_batch_image_audit.py']] },
        ],
      });
    },
  });

  // =========================================================================
  // Ch.02: 기하 변환 & ROI (4 Slides)
  // =========================================================================
  DECK.slide({
    id: 'ch02-concept',
    part: 'p1',
    chap: 'Ch.02 개념 & 도식 (1/4)',
    theme: 'white',
    title: 'Ch.02 · 이동·회전·Affine(3점) vs Homography(4점 원근 보정)',
    notes: '기울어진 계기판이나 문서를 정면 직사각형으로 펴기 위해서는 3점 Affine이 아닌 4점 Homography(원근 변환)가 필요합니다.',
    build(el, A) {
      const T = title(el, 'PART 1 · CH.02 GEOMETRY & ROI', '3점 <span class="hb">Affine</span> vs 4점 <span class="hl">Homography 원근 보정</span>', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const svgCard = card(el, { x: 100, y: 205, w: 1040, h: 615, pad: 24 });
      svgCard.innerHTML = `<div class="h4" style="margin-bottom:10px">기울어진 계기판(tilted_panel.png) 정면 보정 원리</div>
        <div class="svg-diagram-wrap" style="height:520px">
          <svg viewBox="0 0 960 440" role="img" aria-label="3점 Affine과 4점 Homography 원근 변환 비교 도식">
            <rect x="20" y="20" width="440" height="400" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="240" y="54" text-anchor="middle" font-size="20" font-weight="800" fill="#1E4FD0">Affine 변환 (2×3 · 3점 매핑)</text>
            <polygon points="90,140 270,115 320,260 140,285" fill="#DBEAFE" stroke="#2563EB" stroke-width="3"/>
            <circle cx="90" cy="140" r="7" fill="#DC2626"/><circle cx="270" cy="115" r="7" fill="#DC2626"/><circle cx="140" cy="285" r="7" fill="#DC2626"/>
            <text x="240" y="338" text-anchor="middle" font-size="16" font-weight="700" fill="#334155">평행선 유지 (이동·회전·스케일·전단)</text>
            <text x="240" y="370" text-anchor="middle" font-size="14.5" fill="#64748B">원근 왜곡(사다리꼴)은 완전히 펴지 못함</text>

            <rect x="500" y="20" width="440" height="400" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="720" y="54" text-anchor="middle" font-size="20" font-weight="800" fill="#0B8A5F">Homography (3×3 · 4점 매핑)</text>
            <polygon points="555,130 695,105 715,280 540,260" fill="#FEF3C7" stroke="#D97706" stroke-width="2.6"/>
            <text x="752" y="205" text-anchor="middle" font-size="30" font-weight="800" fill="#0B8A5F">→</text>
            <rect x="785" y="115" width="125" height="160" rx="6" fill="#D5F2E6" stroke="#0B8A5F" stroke-width="2.6"/>
            <circle cx="555" cy="130" r="6" fill="#DC2626"/><circle cx="695" cy="105" r="6" fill="#DC2626"/>
            <circle cx="715" cy="280" r="6" fill="#DC2626"/><circle cx="540" cy="260" r="6" fill="#DC2626"/>
            <text x="720" y="338" text-anchor="middle" font-size="16" font-weight="700" fill="#334155">사다리꼴 → 정면 직사각형 복원</text>
            <text x="720" y="370" text-anchor="middle" font-size="14.5" fill="#64748B">필수: 좌상 → 우상 → 우하 → 좌하 순서</text>
          </svg>
        </div>`;
      A(svgCard, 'up', 0.1, { dur: 0.42 });

      const rightCard = card(el, { x: 1170, y: 205, w: 650, h: 615, pad: 26 });
      rightCard.innerHTML = `<div class="h4" style="margin-bottom:14px">Ch.02 실무 포인트</div>
        <div class="mini-card-grid" style="grid-template-columns:1fr;gap:14px">
          <div class="mini-card"><strong>1. 축소 vs 확대 보간법</strong><span>축소는 <code>INTER_AREA</code>, 확대는 <code>INTER_CUBIC</code>/<code>LINEAR</code>가 계단 현상을 줄입니다.</span></div>
          <div class="mini-card"><strong>2. ROI 마우스 vs JSON 설정</strong><span>탐색 시엔 마우스 선택, 운영·CI에선 <code>roi_templates.json</code>으로 재현성을 확보합니다.</span></div>
          <div class="mini-card"><strong>3. 좌표 순서 검증</strong><span>4점 순서가 꼬이면 출력 이미지가 뒤집히거나 모래시계 모양으로 찌그러집니다.</span></div>
        </div>`;
      A(rightCard, 'up', 0.18, { dur: 0.42 });

      const kc = DECK.h('div', 'key-callout', el, `<span class="kc-badge">핵심 기준</span><span><b>평행선 유지</b>면 Affine(3점), <b>비틀린 원근 복원</b>이면 Homography(4점)를 선택하세요.</span>`);
      A(kc, 'up', 0.26, { dur: 0.4 });
    },
  });

  DECK.slide({
    id: 'ch02-table',
    part: 'p1',
    chap: 'Ch.02 비교표 (2/4)',
    theme: 'paper',
    title: 'Ch.02 · Resize 보간법 4종 & 기하 변환 비교표',
    notes: '속도·화질·용도에 따라 보간법을 고르고, 회전·반전·Affine·Perspective의 자유도 차이를 확인합니다.',
    build(el, A) {
      const T = title(el, 'PART 1 · CH.02 INTERPOLATION & TRANSFORMS', 'Resize <span class="hl">보간법 4종</span> 및 기하 변환 비교', { y: 46 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const c1 = card(el, { x: 100, y: 205, w: 1720, h: 315, pad: 24 });
      c1.innerHTML = `<div class="h4" style="margin-bottom:10px">Resize 보간법 선택 기준</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="보간법 비교표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">보간법</th><th scope="col">계산 방식</th><th scope="col">속도</th><th scope="col">추천 상황</th></tr></thead>
            <tbody>
              <tr><th scope="row"><code>INTER_NEAREST</code></th><td>가장 가까운 픽셀 복사</td><td>매우 빠름</td><td>세그멘테이션 마스크(라벨 정수 보존)</td></tr>
              <tr><th scope="row"><code>INTER_LINEAR</code></th><td>주변 2×2 가중 평균</td><td>빠름</td><td>일반 확대·실시간 스트림 기본값</td></tr>
              <tr><th scope="row"><code>INTER_AREA</code></th><td>픽셀 영역 평균</td><td>보통</td><td><b>이미지 축소</b> (모아레·계단 최소화)</td></tr>
              <tr><th scope="row"><code>INTER_CUBIC</code></th><td>주변 4×4 3차 보간</td><td>느림</td><td>고화질 확대·문서/OCR 정밀 리사이즈</td></tr>
            </tbody>
          </table>
        </div>`;
      A(c1, 'up', 0.1, { dur: 0.4 });

      const c2 = card(el, { x: 100, y: 550, w: 1720, h: 310, pad: 24 });
      c2.innerHTML = `<div class="h4" style="margin-bottom:10px">기하 변환 3단계 비교</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="기하 변환 비교표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">변환</th><th scope="col">행렬 크기</th><th scope="col">필요 대응점</th><th scope="col">보존 성질 / 활용</th></tr></thead>
            <tbody>
              <tr><th scope="row">Crop / Flip / Rotate</th><td>인덱싱 · 2×3</td><td>0 ~ 1개</td><td>크기·각도 보존 / 단순 ROI 추출·방향 보정</td></tr>
              <tr><th scope="row">Affine (<code>warpAffine</code>)</th><td>2 × 3</td><td>3점</td><td>평행선 보존 / 카메라 미세 기울기·전단 보정</td></tr>
              <tr><th scope="row">Perspective (<code>warpPerspective</code>)</th><td>3 × 3</td><td>4점</td><td>직선만 보존 / 기울어진 계기판·문서 정면화</td></tr>
            </tbody>
          </table>
        </div>`;
      A(c2, 'up', 0.18, { dur: 0.4 });
    },
  });

  DECK.slide({
    id: 'ch02-viz',
    part: 'p1',
    chap: 'Ch.02 시각화 (3/4)',
    theme: 'white',
    title: 'Ch.02 · 시각화 대시보드 (기하·원근·ROI)',
    notes: 'Ch.02 시각화 대시보드에서 보간법, 자유도, 4점 Homography 흐름을 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 1 · CH.02 VISUAL DASHBOARD',
        heading: 'Ch.02 <span class="hb">기하 변환 &amp; ROI</span> 시각화 대시보드',
        href: 'viz/ch02_geometry_and_roi.html',
        iframeTitle: 'Ch.02 기하 변환과 ROI 시각화 대시보드',
        leftTitle: '관찰 포인트',
        bullets: [
          '<b>축소</b>는 <code>INTER_AREA</code>, <b>라벨 마스크</b>는 <code>INTER_NEAREST</code>를 씁니다.',
          '<b>ROI 재현성</b>을 위해 마우스 선택 대신 JSON 좌표 템플릿을 분리 저장합니다.',
          '<b>Homography</b> 4점 정렬 후 정면 보정하면 후속 OCR·결함 탐지가 단순해집니다.',
        ],
        links: [['doc', 'Ch.02 교안', 'docs/ch02_geometry_and_roi.md']],
      });
    },
  });

  DECK.slide({
    id: 'ch02-code',
    part: 'p1',
    chap: 'Ch.02 코드 허브 (4/4)',
    theme: 'paper',
    title: 'Ch.02 · GitHub 실습 코드 & 노트북 바로가기',
    notes: 'Ch.02 L1_intro 5쌍과 L2_practice 2개 파일 링크를 제공합니다.',
    build(el, A) {
      codeNavSlide(el, A, {
        kicker: 'PART 1 · CH.02 CODE HUB',
        heading: 'Ch.02 기하·ROI <span class="hl">GitHub 코드 바로가기</span>',
        docPath: 'docs/ch02_geometry_and_roi.md',
        readmePath: 'chapters/ch02_geometry_and_roi/README.md',
        vizHref: 'viz/ch02_geometry_and_roi.html',
        flowSteps: [
          { badge: 'L1-01', title: 'Resize 보간법', tone: 'blue' },
          { badge: 'L1-02', title: 'Crop·Flip·Rotate', tone: 'blue' },
          { badge: 'L1-03', title: 'Affine 3점', tone: 'teal' },
          { badge: 'L1-04', title: 'Homography 4점', tone: 'amber' },
          { badge: 'L2-01~02', title: '계기판·배치 ROI', tone: 'green' },
        ],
        files: [
          { level: 'L1_intro', title: 'L1_01_resize_interpolations', desc: 'NEAREST/LINEAR/AREA/CUBIC 화질·속도 비교', output: '비교 그리드 PNG', links: [['ipynb', '.ipynb', 'chapters/ch02_geometry_and_roi/L1_intro/L1_01_resize_interpolations.ipynb'], ['py', '.py', 'chapters/ch02_geometry_and_roi/L1_intro/L1_01_resize_interpolations.py']] },
          { level: 'L1_intro', title: 'L1_02_crop_flip_rotate', desc: 'ROI 슬라이싱, 상하좌우 반전, 임의 각도 회전', output: '변환 PNG', links: [['ipynb', '.ipynb', 'chapters/ch02_geometry_and_roi/L1_intro/L1_02_crop_flip_rotate.ipynb'], ['py', '.py', 'chapters/ch02_geometry_and_roi/L1_intro/L1_02_crop_flip_rotate.py']] },
          { level: 'L1_intro', title: 'L1_03_affine_transform', desc: '3개 대응점으로 평행선 유지 아핀 변환', output: 'affine PNG', links: [['ipynb', '.ipynb', 'chapters/ch02_geometry_and_roi/L1_intro/L1_03_affine_transform.ipynb'], ['py', '.py', 'chapters/ch02_geometry_and_roi/L1_intro/L1_03_affine_transform.py']] },
          { level: 'L1_intro', title: 'L1_04_perspective_homography', desc: '4개 코너 좌표 기반 원근 보정(warpPerspective)', output: 'rectified PNG', links: [['ipynb', '.ipynb', 'chapters/ch02_geometry_and_roi/L1_intro/L1_04_perspective_homography.ipynb'], ['py', '.py', 'chapters/ch02_geometry_and_roi/L1_intro/L1_04_perspective_homography.py']] },
          { level: 'L1_intro', title: 'L1_05_roi_mouse_vs_config', desc: 'Head 마우스 선택과 Headless JSON 설정 분리', output: 'ROI PNG', links: [['ipynb', '.ipynb', 'chapters/ch02_geometry_and_roi/L1_intro/L1_05_roi_mouse_vs_config.ipynb'], ['py', '.py', 'chapters/ch02_geometry_and_roi/L1_intro/L1_05_roi_mouse_vs_config.py']] },
          { level: 'L2_practice', title: 'L2_01_panel_perspective_rectifier', desc: 'panel_corners.json 자동 정렬 및 계기판 정면화', output: 'rectified_panel.png', links: [['py', '.py', 'chapters/ch02_geometry_and_roi/L2_practice/L2_01_panel_perspective_rectifier.py']] },
          { level: 'L2_practice', title: 'L2_02_batch_roi_cropper', desc: 'roi_templates.json 기반 다중 이미지 일괄 크롭', output: 'crops/*.png', links: [['py', '.py', 'chapters/ch02_geometry_and_roi/L2_practice/L2_02_batch_roi_cropper.py']] },
        ],
      });
    },
  });
})();
