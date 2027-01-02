/* Part 2 (13 Slides) — Ch.03 명암·색공간, Ch.04 필터·이진화, Ch.05 엣지·모폴로지·컨투어 */
(function () {
  const { title, card, abbr, diagramCard, partDividerSlide, vizLayout, codeNavSlide, branchSvg } = UI;

  DECK.slide({
    id: 'p2-intro',
    part: 'p2',
    chap: 'Part 2 인트로',
    theme: 'ink',
    dots: true,
    title: 'Part 2 · 명암·필터링·엣지·컨투어 (Ch.03~05)',
    notes: 'Part 2는 고전 컴퓨터 비전 전처리의 핵심인 명암/색상 보정, 노이즈 제거/이진화, 그리고 엣지·모폴로지·컨투어 결함 탐지를 다룹니다.',
    build(el, A) {
      partDividerSlide(el, A, {
        kicker: 'PART 2 · CH.03 ~ CH.05',
        heading: '명암·필터링 &amp; <span class="hl">엣지·컨투어 결함 탐지</span>',
        badge: '3 Chapters · 13 Slides',
        badgeBg: 'rgba(245,165,36,.22)',
        badgeFg: '#FCD34D',
        diagramTitle: 'Part 2 처리 흐름',
        steps: [
          { badge: '01', title: 'Ch.03 명암·색상', sub: 'CLAHE · HSV 마스킹', tone: 'amber' },
          { badge: '02', title: '노이즈 진단', sub: '가우시안 · 소금후추', tone: 'slate' },
          { badge: '03', title: 'Ch.04 필터링', sub: 'Median · Bilateral', tone: 'blue' },
          { badge: '04', title: '이진화', sub: 'Otsu · Adaptive', tone: 'teal' },
          { badge: '05', title: 'Ch.05 엣지·형태', sub: 'Canny · Open/Close', tone: 'violet' },
          { badge: '06', title: '컨투어·결함', sub: 'minAreaRect · 차영상', tone: 'green' },
        ],
        tableTitle: 'Part 2 포함 챕터',
        rows: [
          ['Ch.03', '명암·색공간', '클리핑, 히스토그램, HE vs CLAHE, HSV 마스킹', 'chapters/ch03_color_and_histogram'],
          ['Ch.04', '필터·이진화', 'Gaussian/Median/Bilateral, Otsu/Adaptive', 'chapters/ch04_filter_and_threshold'],
          ['Ch.05', '엣지·컨투어', 'Sobel/Canny, 모폴로지, 계층, 차영상 결함 탐지', 'chapters/ch05_edge_morph_contour'],
        ],
        highlights: [
          ['역광 해법', 'RGB 전체 대신 LAB의 L 채널에만 CLAHE를 적용해 색 왜곡 없이 암부를 복원'],
          ['불균일 조명', '전역 Otsu가 실패하는 그림자 환경에서는 지역 기반 Adaptive Threshold로 전환'],
        ],
        callout: '어둡고 노이즈가 많은 부품 사진에서 스크래치 결함 영역만 깨끗하게 분리하려면?',
        abbr: [['HE', 'Histogram Equalization'], ['HSV', 'Hue-Saturation-Value'], ['LAB', 'Lightness-a-b Color Space']],
      });
    },
  });

  // =========================================================================
  // Ch.03: 명암·히스토그램 & HSV 색공간 (4 Slides)
  // =========================================================================
  DECK.slide({
    id: 'ch03-concept',
    part: 'p2',
    chap: 'Ch.03 개념 & 도식 (1/4)',
    theme: 'white',
    title: 'Ch.03 · 히스토그램 평활화(HE) vs CLAHE & HSV 마스킹',
    notes: '전역 평활화(HE)가 역광 영역을 과포화시키는 반면 CLAHE는 타일 단위 대비 제한으로 자연스럽게 개선합니다.',
    build(el, A) {
      const T = title(el, 'PART 2 · CH.03 COLOR & HISTOGRAM', '역광을 살리는 <span class="hb">CLAHE</span> &amp; 조명 강인 <span class="hl">HSV 마스킹</span>', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const svgCard = card(el, { x: 100, y: 205, w: 980, h: 615, pad: 24 });
      svgCard.innerHTML = `<div class="h4" style="margin-bottom:10px">RGB 혼합 밝기 vs LAB(L 분리) · HSV(H 분리)</div>
        <div class="svg-diagram-wrap" style="height:520px">
          <svg viewBox="0 0 900 440" role="img" aria-label="전역 HE 대비 CLAHE 타일 평활화와 HSV 색상 분리 도식">
            <rect x="20" y="24" width="415" height="390" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="227" y="58" text-anchor="middle" font-size="19" font-weight="800" fill="#0F1B3D">HE(전역) vs CLAHE(지역)</text>
            <rect x="52" y="96" width="160" height="118" rx="12" fill="#FEE2E2" stroke="#EF4444" stroke-width="2.2"/>
            <text x="132" y="142" text-anchor="middle" font-size="17" font-weight="800" fill="#991B1B">전역 HE</text>
            <text x="132" y="176" text-anchor="middle" font-size="13.5" fill="#7F1D1D">역광 백화·노이즈 증폭</text>
            <rect x="242" y="96" width="160" height="118" rx="12" fill="#D5F2E6" stroke="#0B8A5F" stroke-width="2.2"/>
            <text x="322" y="142" text-anchor="middle" font-size="17" font-weight="800" fill="#065F46">CLAHE</text>
            <text x="322" y="176" text-anchor="middle" font-size="13.5" fill="#065F46">clipLimit + tileGrid</text>
            <rect x="52" y="240" width="350" height="146" rx="12" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1.8"/>
            <text x="227" y="280" text-anchor="middle" font-size="16" font-weight="700" fill="#1E3A8A">안전한 uint8 산술 원칙</text>
            <text x="227" y="316" text-anchor="middle" font-size="14.5" fill="#1E40AF">img + 50 (오버플로!) → cv2.add / np.clip</text>
            <text x="227" y="350" text-anchor="middle" font-size="14" fill="#3B82F6">0~255 포화 연산으로 색 반전 방지</text>

            <rect x="465" y="24" width="415" height="390" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="672" y="58" text-anchor="middle" font-size="19" font-weight="800" fill="#0F1B3D">HSV 채널 구조 (OpenCV)</text>
            <rect x="500" y="98" width="345" height="72" rx="12" fill="#FEF3C7" stroke="#F59E0B" stroke-width="2"/>
            <text x="672" y="130" text-anchor="middle" font-size="17" font-weight="800" fill="#92400E">H (색상, Hue) · 0 ~ 179</text>
            <text x="672" y="156" text-anchor="middle" font-size="13.5" fill="#78350F">빨강은 0~10 &amp; 170~179 두 구간 결합 필요</text>
            <rect x="500" y="190" width="345" height="72" rx="12" fill="#DBEAFE" stroke="#3B82F6" stroke-width="2"/>
            <text x="672" y="222" text-anchor="middle" font-size="17" font-weight="800" fill="#1E3A8A">S (채도, Saturation) · 0 ~ 255</text>
            <text x="672" y="248" text-anchor="middle" font-size="13.5" fill="#1E40AF">색의 선명도 (회색/배경 제거 기준)</text>
            <rect x="500" y="282" width="345" height="72" rx="12" fill="#E2E8F0" stroke="#64748B" stroke-width="2"/>
            <text x="672" y="314" text-anchor="middle" font-size="17" font-weight="800" fill="#0F172A">V (명도, Value) · 0 ~ 255</text>
            <text x="672" y="340" text-anchor="middle" font-size="13.5" fill="#334155">조명 밝기 (어두운 그림자 구간 분리)</text>
          </svg>
        </div>`;
      A(svgCard, 'up', 0.1, { dur: 0.42 });

      const rightCard = card(el, { x: 1110, y: 205, w: 710, h: 615, pad: 26 });
      rightCard.innerHTML = `<div class="h4" style="margin-bottom:14px">초급자 자주 하는 실수</div>
        <div class="mini-card-grid" style="grid-template-columns:1fr;gap:14px">
          <div class="mini-card"><strong>1. NumPy 단순 덧셈 오버플로</strong><span><code>uint8(250)+10 == 4</code>로 밝은 곳이 검게 깨집니다. <code>cv2.convertScaleAbs</code> 또는 <code>np.clip</code>을 사용하세요.</span></div>
          <div class="mini-card"><strong>2. 컬러 3채널 전체 평활화</strong><span>BGR 각각에 HE를 걸면 색 균형이 무너집니다. LAB의 <code>L</code> 채널만 보정하세요.</span></div>
          <div class="mini-card"><strong>3. 빨간색 HSV 경계 누락</strong><span>Hue는 0과 179가 맞닿은 원형이므로 빨강 마스킹 시 2개 <code>inRange</code>를 OR 결합합니다.</span></div>
        </div>`;
      A(rightCard, 'up', 0.18, { dur: 0.42 });
    },
  });

  DECK.slide({
    id: 'ch03-table',
    part: 'p2',
    chap: 'Ch.03 비교표 (2/4)',
    theme: 'paper',
    title: 'Ch.03 · 대비 개선 및 색공간 선택 비교표',
    notes: '명암 대비 개선 기법과 색공간별 강점을 표로 정리합니다.',
    build(el, A) {
      const T = title(el, 'PART 2 · CH.03 COMPARISON', '명암 개선 &amp; <span class="hl">색공간 선택 비교표</span>', { y: 46 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const diag = diagramCard(el, {
        x: 100, y: 196, w: 760, h: 680, pad: 22,
        title: '목적별 색공간 분기',
        badge: '1 → 3 분기',
        badgeBg: '#FDEFD3',
        badgeFg: '#9A5B00',
        boxH: 585,
        svg: branchSvg({
          source: { title: 'BGR 원본', sub: 'lowlight_backlit_part', tone: 'slate' },
          branches: [
            { edge: '대비 보정', title: 'LAB (L 채널)', sub: 'CLAHE 적용 후 BGR 복원', tone: 'green' },
            { edge: '색상 분리', title: 'HSV (H 채널)', sub: 'inRange 컬러 마커 추출', tone: 'amber' },
            { edge: '밝기 분포', title: 'Grayscale', sub: 'calcHist 히스토그램 진단', tone: 'blue' },
          ],
          ariaLabel: 'Ch.03 색공간 선택 3분기 다이어그램',
        }),
      });
      A(diag, 'up', 0.1, { dur: 0.42 });

      const right = card(el, { x: 890, y: 196, w: 930, h: 680, pad: 26 });
      right.innerHTML = `<div class="h4" style="margin-bottom:14px">대비 개선 기법 3종 비교</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="대비 개선 기법 비교">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">기법</th><th scope="col">파라미터</th><th scope="col">장점</th><th scope="col">주의점</th></tr></thead>
            <tbody>
              <tr><th scope="row">선형 밝기/대비</th><td><code>alpha</code>, <code>beta</code></td><td>가장 빠르고 직관적</td><td>역광·암부 동시 해결 불가</td></tr>
              <tr><th scope="row">전역 HE</th><td>없음</td><td>전체 대비 일괄 확장</td><td>밝은 영역 포화·노이즈 증폭</td></tr>
              <tr><th scope="row">CLAHE</th><td><code>clipLimit</code>, <code>tileGridSize</code></td><td>암부 복원 + 노이즈 억제</td><td>타일 크기 너무 작으면 격자감</td></tr>
            </tbody>
          </table>
        </div>
        <div class="mini-card-grid" style="grid-template-columns:1fr;gap:14px;margin-top:20px">
          <div class="mini-card"><strong>L2_01 저조도 CLAHE 개선기</strong><span>LAB <code>L</code> 채널만 보정해 4색 마커 색상을 유지하면서 스크래치 시인성을 높입니다.</span></div>
          <div class="mini-card"><strong>L2_02 HSV 컬러 인스펙터</strong><span>빨강/초록/파랑/노랑 마커의 픽셀 면적 비율과 중심 좌표를 자동 집계합니다.</span></div>
        </div>`;
      A(right, 'up', 0.18, { dur: 0.42 });
    },
  });

  DECK.slide({
    id: 'ch03-viz',
    part: 'p2',
    chap: 'Ch.03 시각화 (3/4)',
    theme: 'white',
    title: 'Ch.03 · 시각화 대시보드 (명암·히스토그램·HSV)',
    notes: 'Ch.03 시각화 대시보드 링크입니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 2 · CH.03 VISUAL DASHBOARD',
        heading: 'Ch.03 <span class="hb">명암·히스토그램 &amp; HSV</span> 시각화',
        href: 'viz/ch03_color_and_histogram.html',
        iframeTitle: 'Ch.03 명암 히스토그램과 HSV 시각화 대시보드',
        leftTitle: '관찰 포인트',
        bullets: [
          '<b>히스토그램 쏠림</b>: 좌측 쏠림은 저조도, 우측 포화는 역광 과노출을 의미합니다.',
          '<b>CLAHE 권장값</b>: 보통 <code>clipLimit=2.0~3.0</code>, <code>tileGridSize=(8,8)</code>부터 시작합니다.',
          '<b>빨간색 HSV</b>: <code>0~10</code>과 <code>170~179</code> 두 구간을 합쳐야 누락이 없습니다.',
        ],
        links: [['doc', 'Ch.03 교안', 'docs/ch03_color_and_histogram.md']],
      });
    },
  });

  DECK.slide({
    id: 'ch03-code',
    part: 'p2',
    chap: 'Ch.03 코드 허브 (4/4)',
    theme: 'paper',
    title: 'Ch.03 · GitHub 실습 코드 & 노트북 바로가기',
    notes: 'Ch.03 L1_intro 5쌍과 L2_practice 2개 파일 링크를 제공합니다.',
    build(el, A) {
      codeNavSlide(el, A, {
        kicker: 'PART 2 · CH.03 CODE HUB',
        heading: 'Ch.03 명암·색공간 <span class="hl">GitHub 코드 바로가기</span>',
        docPath: 'docs/ch03_color_and_histogram.md',
        readmePath: 'chapters/ch03_color_and_histogram/README.md',
        vizHref: 'viz/ch03_color_and_histogram.html',
        flowSteps: [
          { badge: 'L1-01', title: '밝기·대비 클립', tone: 'amber' },
          { badge: 'L1-02', title: '히스토그램 분석', tone: 'amber' },
          { badge: 'L1-03', title: 'HE vs CLAHE', tone: 'blue' },
          { badge: 'L1-04~05', title: 'HSV/LAB·마스킹', tone: 'teal' },
          { badge: 'L2-01~02', title: 'CLAHE·색상 검사', tone: 'green' },
        ],
        files: [
          { level: 'L1_intro', title: 'L1_01_brightness_contrast_clip', desc: '오버플로 방지 밝기·대비 포화 연산', output: '비교 PNG', links: [['ipynb', '.ipynb', 'chapters/ch03_color_and_histogram/L1_intro/L1_01_brightness_contrast_clip.ipynb'], ['py', '.py', 'chapters/ch03_color_and_histogram/L1_intro/L1_01_brightness_contrast_clip.py']] },
          { level: 'L1_intro', title: 'L1_02_histogram_calc_plot', desc: 'cv2.calcHist 밝기·채널 히스토그램 시각화', output: 'hist PNG', links: [['ipynb', '.ipynb', 'chapters/ch03_color_and_histogram/L1_intro/L1_02_histogram_calc_plot.ipynb'], ['py', '.py', 'chapters/ch03_color_and_histogram/L1_intro/L1_02_histogram_calc_plot.py']] },
          { level: 'L1_intro', title: 'L1_03_he_and_clahe', desc: '전역 HE vs LAB CLAHE 대비 개선 비교', output: 'clahe PNG', links: [['ipynb', '.ipynb', 'chapters/ch03_color_and_histogram/L1_intro/L1_03_he_and_clahe.ipynb'], ['py', '.py', 'chapters/ch03_color_and_histogram/L1_intro/L1_03_he_and_clahe.py']] },
          { level: 'L1_intro', title: 'L1_04_hsv_lab_conversion', desc: 'HSV·CIE-LAB 색공간 변환 및 채널 분리', output: '채널 그리드', links: [['ipynb', '.ipynb', 'chapters/ch03_color_and_histogram/L1_intro/L1_04_hsv_lab_conversion.ipynb'], ['py', '.py', 'chapters/ch03_color_and_histogram/L1_intro/L1_04_hsv_lab_conversion.py']] },
          { level: 'L1_intro', title: 'L1_05_hsv_inrange_masking', desc: 'inRange 및 빨간색 2구간 OR 마스킹', output: 'mask PNG', links: [['ipynb', '.ipynb', 'chapters/ch03_color_and_histogram/L1_intro/L1_05_hsv_inrange_masking.ipynb'], ['py', '.py', 'chapters/ch03_color_and_histogram/L1_intro/L1_05_hsv_inrange_masking.py']] },
          { level: 'L2_practice', title: 'L2_01_lowlight_clahe_enhancer', desc: '저조도·역광 부품 자동 CLAHE 개선 파이프라인', output: 'enhanced.png', links: [['py', '.py', 'chapters/ch03_color_and_histogram/L2_practice/L2_01_lowlight_clahe_enhancer.py']] },
          { level: 'L2_practice', title: 'L2_02_hsv_color_inspector', desc: '4색 마커 면적·검출 리포트 JSON 출력', output: 'color_report.json', links: [['py', '.py', 'chapters/ch03_color_and_histogram/L2_practice/L2_02_hsv_color_inspector.py']] },
        ],
      });
    },
  });

  // =========================================================================
  // Ch.04: 노이즈 필터링 & 이진화 (4 Slides)
  // =========================================================================
  DECK.slide({
    id: 'ch04-concept',
    part: 'p2',
    chap: 'Ch.04 개념 & 도식 (1/4)',
    theme: 'white',
    title: 'Ch.04 · 노이즈별 필터 선택 & Otsu vs Adaptive 이진화',
    notes: '노이즈 성격에 맞지 않는 필터를 쓰면 경계가 뭉개지며, 그림자가 있는 사진은 Adaptive Threshold로 이진화해야 합니다.',
    build(el, A) {
      const T = title(el, 'PART 2 · CH.04 FILTER & THRESHOLD', '노이즈별 <span class="hb">필터 선택</span>과 <span class="hl">Adaptive 이진화</span>', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const svgCard = card(el, { x: 100, y: 205, w: 980, h: 615, pad: 24 });
      svgCard.innerHTML = `<div class="h4" style="margin-bottom:10px">노이즈 유형 → 최적 필터 &amp; 이진화 매핑</div>
        <div class="svg-diagram-wrap" style="height:520px">
          <svg viewBox="0 0 900 440" role="img" aria-label="가우시안 소금후추 노이즈 필터와 전역 적응형 이진화 비교 도식">
            <rect x="20" y="24" width="420" height="390" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="230" y="58" text-anchor="middle" font-size="19" font-weight="800" fill="#0F1B3D">노이즈 제거 필터 3형제</text>
            <rect x="52" y="96" width="356" height="84" rx="12" fill="#DBEAFE" stroke="#3B82F6" stroke-width="2"/>
            <text x="230" y="130" text-anchor="middle" font-size="17" font-weight="800" fill="#1E3A8A">Gaussian Blur</text>
            <text x="230" y="158" text-anchor="middle" font-size="14" fill="#1E40AF">가우시안 노이즈 · 빠름 · 경계 약간 뭉개짐</text>
            <rect x="52" y="200" width="356" height="84" rx="12" fill="#FEF3C7" stroke="#F59E0B" stroke-width="2"/>
            <text x="230" y="234" text-anchor="middle" font-size="17" font-weight="800" fill="#92400E">Median Blur</text>
            <text x="230" y="262" text-anchor="middle" font-size="14" fill="#78350F">소금·후추(점) 노이즈 제거 최강</text>
            <rect x="52" y="304" width="356" height="84" rx="12" fill="#D5F2E6" stroke="#0B8A5F" stroke-width="2"/>
            <text x="230" y="338" text-anchor="middle" font-size="17" font-weight="800" fill="#065F46">Bilateral Filter</text>
            <text x="230" y="366" text-anchor="middle" font-size="14" fill="#065F46">엣지(경계선) 보존 · 연산량 가장 높음</text>

            <rect x="464" y="24" width="416" height="390" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="672" y="58" text-anchor="middle" font-size="19" font-weight="800" fill="#0F1B3D">이진화: 전역 vs 지역</text>
            <rect x="496" y="102" width="352" height="122" rx="12" fill="#FEE2E2" stroke="#EF4444" stroke-width="2"/>
            <text x="672" y="146" text-anchor="middle" font-size="17.5" font-weight="800" fill="#991B1B">Global / Otsu</text>
            <text x="672" y="180" text-anchor="middle" font-size="14" fill="#7F1D1D">전체에 단일 T 적용 → 조명 균일할 때 최적</text>
            <rect x="496" y="252" width="352" height="122" rx="12" fill="#EDE9FE" stroke="#7C3AED" stroke-width="2"/>
            <text x="672" y="296" text-anchor="middle" font-size="17.5" font-weight="800" fill="#5B21B6">Adaptive Threshold</text>
            <text x="672" y="330" text-anchor="middle" font-size="14" fill="#5B21B6">주변 blockSize별 T 계산 → 그림자·역광에 강함</text>
          </svg>
        </div>`;
      A(svgCard, 'up', 0.1, { dur: 0.42 });

      const rightCard = card(el, { x: 1110, y: 205, w: 710, h: 615, pad: 26 });
      rightCard.innerHTML = `<div class="h4" style="margin-bottom:14px">실무 튜닝 팁</div>
        <div class="mini-card-grid" style="grid-template-columns:1fr;gap:14px">
          <div class="mini-card"><strong>1. 홀수 커널 크기</strong><span>Blur/Median 커널과 Adaptive <code>blockSize</code>는 대칭 중심을 위해 항상 <b>3, 5, 7, 11...</b> 홀수를 씁니다.</span></div>
          <div class="mini-card"><strong>2. PSNR &amp; 처리 시간 벤치</strong><span><code>L2_01_filter_speed_quality_bench</code>로 속도와 화질 트레이드오프를 수치로 비교합니다.</span></div>
          <div class="mini-card"><strong>3. 이진화 전 블러 1회</strong><span>약한 블러로 미세 잡음을 먼저 줄여야 이진화 결과에 구멍/점 노이즈가 적습니다.</span></div>
        </div>`;
      A(rightCard, 'up', 0.18, { dur: 0.42 });
    },
  });

  DECK.slide({
    id: 'ch04-table',
    part: 'p2',
    chap: 'Ch.04 비교표 (2/4)',
    theme: 'paper',
    title: 'Ch.04 · 필터링 4종 & 이진화 3종 비교표',
    notes: '필터의 속도와 엣지 보존력, 이진화 기법의 조명 내성을 비교합니다.',
    build(el, A) {
      const T = title(el, 'PART 2 · CH.04 FILTER & THRESHOLD MATRIX', '필터링 4종 &amp; <span class="hl">이진화 3종 비교표</span>', { y: 46 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const c1 = card(el, { x: 100, y: 205, w: 1720, h: 325, pad: 24 });
      c1.innerHTML = `<div class="h4" style="margin-bottom:10px">공간 필터링 비교</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="공간 필터 비교표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">필터</th><th scope="col">강점</th><th scope="col">엣지 보존</th><th scope="col">처리 속도</th><th scope="col">추천 입력</th></tr></thead>
            <tbody>
              <tr><th scope="row">Average (<code>blur</code>)</th><td>단순 평균·최고 속도</td><td>낮음</td><td>최빠름</td><td>대략적 평활화</td></tr>
              <tr><th scope="row"><code>GaussianBlur</code></th><td>자연스러운 고주파 억제</td><td>보통</td><td>빠름</td><td>가우시안 노이즈·Canny 전처리</td></tr>
              <tr><th scope="row"><code>medianBlur</code></th><td>극단값(0/255) 완벽 제거</td><td>높음</td><td>보통</td><td>소금·후추(Salt &amp; Pepper)</td></tr>
              <tr><th scope="row"><code>bilateralFilter</code></th><td>색차+거리 이중 가중치</td><td><b>매우 높음</b></td><td>느림</td><td>결함 경계 유지 디노이징</td></tr>
            </tbody>
          </table>
        </div>`;
      A(c1, 'up', 0.1, { dur: 0.4 });

      const c2 = card(el, { x: 100, y: 558, w: 1720, h: 300, pad: 24 });
      c2.innerHTML = `<div class="h4" style="margin-bottom:10px">이진화 기법 비교</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="이진화 비교표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">방식</th><th scope="col">임계값 결정</th><th scope="col">불균일 조명 내성</th><th scope="col">추천 상황</th></tr></thead>
            <tbody>
              <tr><th scope="row">Global 고정</th><td>수동 지정 (예: 127)</td><td>낮음</td><td>통제된 조명 환경</td></tr>
              <tr><th scope="row">Otsu 자동</th><td>히스토그램 분산 최소화</td><td>보통</td><td>양봉(전경/배경) 히스토그램</td></tr>
              <tr><th scope="row">Adaptive</th><td>주변 <code>blockSize</code> 평균/가우시안 - C</td><td><b>매우 높음</b></td><td>그림자·역광 문서 및 부품</td></tr>
            </tbody>
          </table>
        </div>`;
      A(c2, 'up', 0.18, { dur: 0.4 });
    },
  });

  DECK.slide({
    id: 'ch04-viz',
    part: 'p2',
    chap: 'Ch.04 시각화 (3/4)',
    theme: 'white',
    title: 'Ch.04 · 시각화 대시보드 (필터링 & 이진화)',
    notes: 'Ch.04 시각화 대시보드 링크입니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 2 · CH.04 VISUAL DASHBOARD',
        heading: 'Ch.04 <span class="hb">필터링 &amp; 이진화</span> 시각화 대시보드',
        href: 'viz/ch04_filter_and_threshold.html',
        iframeTitle: 'Ch.04 필터링과 이진화 시각화 대시보드',
        leftTitle: '관찰 포인트',
        bullets: [
          '<b>소금후추 노이즈</b>가 섞인 이미지에서 Median이 Gaussian보다 월등히 깨끗합니다.',
          '<b>Bilateral</b>은 경계를 살리는 대신 실시간 영상에서는 속도를 측정해야 합니다.',
          '<b>Adaptive</b>의 <code>C</code> 값을 키우면 배경 잔잡음이 줄어듭니다.',
        ],
        links: [['doc', 'Ch.04 교안', 'docs/ch04_filter_and_threshold.md']],
      });
    },
  });

  DECK.slide({
    id: 'ch04-code',
    part: 'p2',
    chap: 'Ch.04 코드 허브 (4/4)',
    theme: 'paper',
    title: 'Ch.04 · GitHub 실습 코드 & 노트북 바로가기',
    notes: 'Ch.04 L1_intro 5쌍과 L2_practice 2개 파일 링크를 제공합니다.',
    build(el, A) {
      codeNavSlide(el, A, {
        kicker: 'PART 2 · CH.04 CODE HUB',
        heading: 'Ch.04 필터·이진화 <span class="hl">GitHub 코드 바로가기</span>',
        docPath: 'docs/ch04_filter_and_threshold.md',
        readmePath: 'chapters/ch04_filter_and_threshold/README.md',
        vizHref: 'viz/ch04_filter_and_threshold.html',
        flowSteps: [
          { badge: 'L1-01', title: '노이즈 생성', tone: 'slate' },
          { badge: 'L1-02~03', title: '필터 4종 비교', tone: 'blue' },
          { badge: 'L1-04', title: 'Global·Otsu', tone: 'amber' },
          { badge: 'L1-05', title: 'Adaptive 이진화', tone: 'violet' },
          { badge: 'L2-01~02', title: '벤치·불균일 조명', tone: 'green' },
        ],
        files: [
          { level: 'L1_intro', title: 'L1_01_synthetic_noise_gen', desc: '가우시안 및 소금후추 노이즈 재현 생성', output: 'noise PNG', links: [['ipynb', '.ipynb', 'chapters/ch04_filter_and_threshold/L1_intro/L1_01_synthetic_noise_gen.ipynb'], ['py', '.py', 'chapters/ch04_filter_and_threshold/L1_intro/L1_01_synthetic_noise_gen.py']] },
          { level: 'L1_intro', title: 'L1_02_blur_gaussian_median', desc: '평균/Gaussian/Median 블러 비교', output: 'blur 그리드', links: [['ipynb', '.ipynb', 'chapters/ch04_filter_and_threshold/L1_intro/L1_02_blur_gaussian_median.ipynb'], ['py', '.py', 'chapters/ch04_filter_and_threshold/L1_intro/L1_02_blur_gaussian_median.py']] },
          { level: 'L1_intro', title: 'L1_03_bilateral_edge_preserve', desc: '엣지 보존 Bilateral 필터 효과 확인', output: 'bilateral PNG', links: [['ipynb', '.ipynb', 'chapters/ch04_filter_and_threshold/L1_intro/L1_03_bilateral_edge_preserve.ipynb'], ['py', '.py', 'chapters/ch04_filter_and_threshold/L1_intro/L1_03_bilateral_edge_preserve.py']] },
          { level: 'L1_intro', title: 'L1_04_global_otsu_threshold', desc: '고정 임계값 vs Otsu 자동 임계값 비교', output: 'otsu PNG', links: [['ipynb', '.ipynb', 'chapters/ch04_filter_and_threshold/L1_intro/L1_04_global_otsu_threshold.ipynb'], ['py', '.py', 'chapters/ch04_filter_and_threshold/L1_intro/L1_04_global_otsu_threshold.py']] },
          { level: 'L1_intro', title: 'L1_05_adaptive_threshold', desc: '역광/그림자 환경 Adaptive Mean/Gaussian 이진화', output: 'adaptive PNG', links: [['ipynb', '.ipynb', 'chapters/ch04_filter_and_threshold/L1_intro/L1_05_adaptive_threshold.ipynb'], ['py', '.py', 'chapters/ch04_filter_and_threshold/L1_intro/L1_05_adaptive_threshold.py']] },
          { level: 'L2_practice', title: 'L2_01_filter_speed_quality_bench', desc: '필터별 PSNR 및 ms 처리 시간 벤치마크', output: 'bench_report.json', links: [['py', '.py', 'chapters/ch04_filter_and_threshold/L2_practice/L2_01_filter_speed_quality_bench.py']] },
          { level: 'L2_practice', title: 'L2_02_uneven_light_binarizer', desc: '불균일 조명 부품 전처리 + Adaptive 이진화', output: 'binarized.png', links: [['py', '.py', 'chapters/ch04_filter_and_threshold/L2_practice/L2_02_uneven_light_binarizer.py']] },
        ],
      });
    },
  });

  // =========================================================================
  // Ch.05: 엣지·모폴로지·컨투어 & 차영상 결함 탐지 (4 Slides)
  // =========================================================================
  DECK.slide({
    id: 'ch05-concept',
    part: 'p2',
    chap: 'Ch.05 개념 & 도식 (1/4)',
    theme: 'white',
    title: 'Ch.05 · 엣지→모폴로지→컨투어→차영상 결함 탐지 파이프라인',
    notes: '엣지 검출 이후 모폴로지로 잔잡음을 없애고 컨투어로 부품·결함의 면적과 외접 사각형을 추출하는 표준 흐름입니다.',
    build(el, A) {
      const T = title(el, 'PART 2 · CH.05 EDGE, MORPH & CONTOUR', '엣지·모폴로지에서 <span class="hb">차영상 결함 탐지</span>까지', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const diag = diagramCard(el, {
        x: 100, y: 205, w: 1720, h: 250, pad: 22,
        title: '고전 비전 외관 검사 5단계 파이프라인',
        badge: 'Canny + Morph + Contour',
        badgeBg: '#D5F2E6',
        badgeFg: '#0B8A5F',
        boxH: 150,
        svg: UI.chainSvg([
          { badge: '01', title: '기울기/엣지', sub: 'Sobel · Canny', tone: 'blue' },
          { badge: '02', title: '모폴로지', sub: 'Open(잡음) · Close(구멍)', tone: 'amber' },
          { badge: '03', title: '컨투어 추출', sub: 'findContours 계층', tone: 'teal' },
          { badge: '04', title: '박스·회전박스', sub: 'boundingRect · minAreaRect', tone: 'violet' },
          { badge: '05', title: '차영상 판정', sub: 'absdiff 결함 위치 표시', tone: 'green' },
        ], { boxH: 92, titleSize: 19, gap: 40, ariaLabel: 'Ch.05 엣지 모폴로지 컨투어 결함 탐지 파이프라인' }),
      });
      A(diag, 'up', 0.1, { dur: 0.42 });

      const cards = [
        ['Sobel / Laplacian vs Canny', 'Sobel은 X/Y 방향 기울기 강도를 구하고, Canny는 가우시안·비최대 억제·이중 임계값으로 <b>1픽셀 얇은 엣지</b>를 만듭니다.'],
        ['Erode/Dilate → Open/Close', '<b>Opening</b>(침식→팽창)은 흰색 점 노이즈를 지우고, <b>Closing</b>(팽창→침식)은 객체 내부의 작은 구멍을 메웁니다.'],
        ['Normal vs Defect 차영상', '<code>reference_clean_part.png</code>와 <code>defective_part.png</code>의 절대차(<code>absdiff</code>)를 이진화하면 스크래치와 찍힘만 남습니다.'],
      ];
      cards.forEach(([h, d], i) => {
        const c = card(el, { x: 100 + i * 586, y: 495, w: 548, h: 325, pad: 28 });
        c.innerHTML = `<div class="h4" style="color:#0B8A5F;margin-bottom:12px">${h}</div><div class="b2" style="font-size:21px;line-height:1.58;color:#3A4766">${d}</div>`;
        A(c, 'up', 0.18 + i * 0.08, { dur: 0.4 });
      });
    },
  });

  DECK.slide({
    id: 'ch05-table',
    part: 'p2',
    chap: 'Ch.05 비교표 (2/4)',
    theme: 'paper',
    title: 'Ch.05 · 모폴로지 4연산 & 컨투어 계층 모드 비교표',
    notes: '모폴로지 연산 목적과 findContours의 RETR 모드 차이를 명확히 비교합니다.',
    build(el, A) {
      const T = title(el, 'PART 2 · CH.05 MORPHOLOGY & CONTOUR', '모폴로지 4연산 &amp; <span class="hl">컨투어 계층 비교표</span>', { y: 46 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const c1 = card(el, { x: 100, y: 205, w: 1720, h: 320, pad: 24 });
      c1.innerHTML = `<div class="h4" style="margin-bottom:10px">모폴로지 핵심 연산</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="모폴로지 연산 비교표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">연산</th><th scope="col">동작</th><th scope="col">시각적 효과</th><th scope="col">주요 용도</th></tr></thead>
            <tbody>
              <tr><th scope="row">Erode (침식)</th><td>커널 최소값</td><td>흰 영역 축소</td><td>미세 돌기 제거·붙은 객체 분리</td></tr>
              <tr><th scope="row">Dilate (팽창)</th><td>커널 최대값</td><td>흰 영역 확장</td><td>끊어진 엣지·문자 연결</td></tr>
              <tr><th scope="row">Open (열기)</th><td>Erode → Dilate</td><td>작은 흰 점 제거</td><td>배경 잔잡음 제거 (크기 유지)</td></tr>
              <tr><th scope="row">Close (닫기)</th><td>Dilate → Erode</td><td>내부 검은 구멍 채움</td><td>결함 마스크·객체 내부 복원</td></tr>
            </tbody>
          </table>
        </div>`;
      A(c1, 'up', 0.1, { dur: 0.4 });

      const c2 = card(el, { x: 100, y: 555, w: 1720, h: 305, pad: 24 });
      c2.innerHTML = `<div class="h4" style="margin-bottom:10px">컨투어 검색 모드 &amp; 박스 함수</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="컨투어 모드 비교표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">항목</th><th scope="col">특징</th><th scope="col">권장 활용</th></tr></thead>
            <tbody>
              <tr><th scope="row"><code>RETR_EXTERNAL</code></th><td>가장 바깥쪽 외곽선만 반환</td><td>단순 부품·객체 개수 카운팅</td></tr>
              <tr><th scope="row"><code>RETR_TREE</code></th><td>부모/자식 중첩 계층 전체 반환</td><td>부품 내부 구멍·마커 포함 검사</td></tr>
              <tr><th scope="row"><code>boundingRect</code> / <code>minAreaRect</code></th><td>축 정렬 박스 / 최소 면적 회전 박스</td><td>크롭 좌표 생성 / 기울기·각도 측정</td></tr>
            </tbody>
          </table>
        </div>`;
      A(c2, 'up', 0.18, { dur: 0.4 });
    },
  });

  DECK.slide({
    id: 'ch05-viz',
    part: 'p2',
    chap: 'Ch.05 시각화 (3/4)',
    theme: 'white',
    title: 'Ch.05 · 시각화 대시보드 (엣지·모폴로지·컨투어)',
    notes: 'Ch.05 시각화 대시보드 링크입니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 2 · CH.05 VISUAL DASHBOARD',
        heading: 'Ch.05 <span class="hb">엣지·모폴로지·컨투어</span> 시각화',
        href: 'viz/ch05_edge_morph_contour.html',
        iframeTitle: 'Ch.05 엣지 모폴로지 컨투어 시각화 대시보드',
        leftTitle: '관찰 포인트',
        bullets: [
          '<b>Canny 이중 임계값</b>은 보통 1:2 또는 1:3 비율(예: 50, 150)로 시작합니다.',
          '<b>면적 필터링</b>: <code>cv2.contourArea(cnt) &gt; min_area</code>로 잔잡음 박스를 걸러냅니다.',
          '<b>차영상 결함 탐지</b>는 위치 정렬과 조명 보정이 선행되어야 오탐이 적습니다.',
        ],
        links: [['doc', 'Ch.05 교안', 'docs/ch05_edge_morph_contour.md']],
      });
    },
  });

  DECK.slide({
    id: 'ch05-code',
    part: 'p2',
    chap: 'Ch.05 코드 허브 (4/4)',
    theme: 'paper',
    title: 'Ch.05 · GitHub 실습 코드 & 노트북 바로가기',
    notes: 'Ch.05 L1_intro 5쌍과 L2_practice 2개 파일 링크를 제공합니다.',
    build(el, A) {
      codeNavSlide(el, A, {
        kicker: 'PART 2 · CH.05 CODE HUB',
        heading: 'Ch.05 엣지·컨투어 <span class="hl">GitHub 코드 바로가기</span>',
        docPath: 'docs/ch05_edge_morph_contour.md',
        readmePath: 'chapters/ch05_edge_morph_contour/README.md',
        vizHref: 'viz/ch05_edge_morph_contour.html',
        flowSteps: [
          { badge: 'L1-01~02', title: 'Sobel·Canny', tone: 'blue' },
          { badge: 'L1-03', title: '모폴로지', tone: 'amber' },
          { badge: 'L1-04', title: '컨투어 계층', tone: 'teal' },
          { badge: 'L1-05', title: '회전 박스', tone: 'violet' },
          { badge: 'L2-01~02', title: 'ROI·차영상 결함', tone: 'green' },
        ],
        files: [
          { level: 'L1_intro', title: 'L1_01_sobel_laplacian_grad', desc: 'X/Y Sobel 기울기 및 Laplacian 2차 미분 엣지', output: 'grad PNG', links: [['ipynb', '.ipynb', 'chapters/ch05_edge_morph_contour/L1_intro/L1_01_sobel_laplacian_grad.ipynb'], ['py', '.py', 'chapters/ch05_edge_morph_contour/L1_intro/L1_01_sobel_laplacian_grad.py']] },
          { level: 'L1_intro', title: 'L1_02_canny_edge_detector', desc: 'Canny 이중 임계값 파라미터별 엣지 비교', output: 'canny PNG', links: [['ipynb', '.ipynb', 'chapters/ch05_edge_morph_contour/L1_intro/L1_02_canny_edge_detector.ipynb'], ['py', '.py', 'chapters/ch05_edge_morph_contour/L1_intro/L1_02_canny_edge_detector.py']] },
          { level: 'L1_intro', title: 'L1_03_morphology_erode_dilate', desc: 'Erode/Dilate/Open/Close 잡음 제거 효과', output: 'morph PNG', links: [['ipynb', '.ipynb', 'chapters/ch05_edge_morph_contour/L1_intro/L1_03_morphology_erode_dilate.ipynb'], ['py', '.py', 'chapters/ch05_edge_morph_contour/L1_intro/L1_03_morphology_erode_dilate.py']] },
          { level: 'L1_intro', title: 'L1_04_contours_hierarchy', desc: 'RETR_EXTERNAL vs RETR_TREE 계층 시각화', output: 'contour PNG', links: [['ipynb', '.ipynb', 'chapters/ch05_edge_morph_contour/L1_intro/L1_04_contours_hierarchy.ipynb'], ['py', '.py', 'chapters/ch05_edge_morph_contour/L1_intro/L1_04_contours_hierarchy.py']] },
          { level: 'L1_intro', title: 'L1_05_bounding_minarearect', desc: '외접 사각형과 최소 면적 회전 박스 비교', output: 'bbox PNG', links: [['ipynb', '.ipynb', 'chapters/ch05_edge_morph_contour/L1_intro/L1_05_bounding_minarearect.ipynb'], ['py', '.py', 'chapters/ch05_edge_morph_contour/L1_intro/L1_05_bounding_minarearect.py']] },
          { level: 'L2_practice', title: 'L2_01_part_contour_roi_pipeline', desc: '부품 윤곽선 검출 및 ROI 자동 크롭 파이프라인', output: 'part_rois/*.png', links: [['py', '.py', 'chapters/ch05_edge_morph_contour/L2_practice/L2_01_part_contour_roi_pipeline.py']] },
          { level: 'L2_practice', title: 'L2_02_reference_diff_defect', desc: '정상 대비 결함 차영상(absdiff) 검출 리포트', output: 'defect_report.json', links: [['py', '.py', 'chapters/ch05_edge_morph_contour/L2_practice/L2_02_reference_diff_defect.py']] },
        ],
      });
    },
  });
})();
