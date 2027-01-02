/* Closing 2장 — 상황별 치트시트 & 다음 학습 단계 로드맵 */
(function () {
  const { title, card, abbr, diagramCard, chainSvg, codeLinkPill } = UI;

  // 1. 상황별 선택 치트시트
  DECK.slide({
    id: 'closing-decision-matrix',
    part: 'closing',
    chap: 'Closing (1/2)',
    theme: 'paper',
    title: 'Closing · 현업 문제별 OpenCV 전처리 치트시트',
    notes: '실무에서 마주치는 대표 증상과 가장 먼저 꺼내야 할 OpenCV 기법·챕터를 한 장에 정리했습니다.',
    build(el, A) {
      const T = title(el, 'CLOSING · DECISION MATRIX', '현업 문제별 <span class="hl">OpenCV 전처리 치트시트</span>', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const tbl = card(el, { x: 100, y: 205, w: 1720, h: 665, pad: 24 });
      tbl.innerHTML = `<div class="table-wrapper" tabindex="0" role="region" aria-label="상황별 OpenCV 기법 선택 매트릭스">
        <table class="tbl tbl-sm">
          <thead><tr><th scope="col">현업 증상 (이전 한계)</th><th scope="col">1순위 해법</th><th scope="col">남은 한계 / 주의할 함정</th><th scope="col">참고 챕터</th></tr></thead>
          <tbody>
            <tr><th scope="row">CI/Docker에서 imshow 오류</th><td><code>VIEW_MODE=headless</code> + <code>shared.viewer</code></td><td>head·headless 패키지 혼재 설치 충돌</td><td>Ch.01</td></tr>
            <tr><th scope="row">기울어진 계기판·문서 판독 실패</th><td>4점 <code>getPerspectiveTransform</code> + warp</td><td>코너 순서 오류 꼬임 · 곡면 왜곡 미해결</td><td>Ch.02</td></tr>
            <tr><th scope="row">역광·저조도 라인 부품 암부 손실</th><td>LAB <code>L</code> 채널에만 <b>CLAHE</b> 적용</td><td>과도한 clipLimit 시 센서 노이즈 증폭</td><td>Ch.03</td></tr>
            <tr><th scope="row">소금후추 노이즈 + 결함 경계 흐림</th><td><b>Median</b> 또는 <b>Bilateral</b> 필터</td><td>Bilateral 연산량 부담 · 과대 커널 손실</td><td>Ch.04</td></tr>
            <tr><th scope="row">불균일 조명 아래 글자/부품 붕괴</th><td><b>Adaptive Threshold</b></td><td>균일 배경 미세 반점 → 모폴로지 보완</td><td>Ch.04</td></tr>
            <tr><th scope="row">정상 대비 스크래치·찍힘 미검출</th><td><code>absdiff</code> → Morph Open → Contour</td><td>위치·조명 편차 오탐 · 정지 영상 한계</td><td>Ch.05</td></tr>
            <tr><th scope="row">웹캠/RTSP 프레임 지연·드롭</th><td><b>멀티스레드 리더</b> + FastAPI MJPEG</td><td>CPU 병목은 멀티프로세스 · 대역폭 고려</td><td>Ch.06</td></tr>
            <tr><th scope="row">YOLO 학습 입력 왜곡·박스 불일치</th><td><b>Letterbox</b> + AlbumentationsX 동기화</td><td>합성 증강 도메인 갭 → 실촬영 검수</td><td>Ch.07</td></tr>
          </tbody>
        </table>
      </div>`;
      A(tbl, 'up', 0.12, { dur: 0.42 });

      abbr(el, [['HE', 'Histogram Equalization'], ['RTSP', 'Real Time Streaming Protocol']]);
    },
  });

  // 2. 다음 단계 4과정 로드맵 (코스명 & 저장소 슬러그만 사용)
  DECK.slide({
    id: 'closing-next-steps',
    part: 'closing',
    chap: 'Closing (2/2)',
    theme: 'ink',
    dots: true,
    title: 'Closing · 완주 이후 4개 연계 과정 로드맵',
    notes: 'OpenCV 전처리와 영상 스트림 실무를 마친 뒤 이어지는 컴퓨터 비전·딥러닝·객체 추적·배포 연계 학습 경로입니다.',
    build(el, A) {
      const T = title(el, 'CLOSING · NEXT STEPS', '완주 이후 이어지는 <span class="hl">4단계 연계 학습 로드맵</span>', { y: 52 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const diag = diagramCard(el, {
        x: 100, y: 215, w: 1720, h: 255, pad: 24,
        title: '권장 연계 학습 경로 (과정명 · 저장소)',
        badge: '4-Course Path',
        badgeBg: 'rgba(75,227,166,.2)',
        badgeFg: '#4BE3A6',
        boxH: 145,
        svg: chainSvg([
          { badge: 'NOW', title: 'OpenCV 실무', sub: 'learn_opencv', tone: 'green' },
          { badge: 'NEXT 1', title: '이미지 전처리 기초', sub: 'learn_cv_preprocessing', tone: 'blue' },
          { badge: 'NEXT 2', title: '딥러닝 기초 & CNN', sub: 'learn_dl_cnn_core', tone: 'teal' },
          { badge: 'NEXT 3', title: '객체탐지 & 트래킹', sub: 'learn_detection_tracking', tone: 'violet' },
          { badge: 'NEXT 4', title: '최적화 & MLOps 서빙', sub: 'learn_optimization_mlops', tone: 'amber' },
        ], { dark: true, boxH: 88, titleSize: 17.5, gap: 30, ariaLabel: '연계 학습 로드맵' }),
      });
      A(diag, 'up', 0.1, { dur: 0.42 });

      const cards = [
        ['1. 이미지 전처리 기초', 'learn_cv_preprocessing', 'VOC/COCO/YOLO 포맷 상호 변환과 대규모 데이터셋 EDA, 증강 파이프라인을 집중 정리합니다.'],
        ['2. 딥러닝 기초 & CNN 원리', 'learn_dl_cnn_core', '퍼셉트론·역전파에서 PyTorch CNN 학습, Grad-CAM XAI, MLflow 실험 추적까지 연결합니다.'],
        ['3. 전이학습·객체탐지 & 실시간 트래킹', 'learn_detection_tracking', 'Ch.07에서 준비한 Letterbox/AlbumentationsX 데이터셋으로 YOLO 탐지와 실시간 추적을 구현합니다.'],
        ['4. 딥러닝 최적화·경량화 & MLOps 서빙', 'learn_optimization_mlops', 'Ch.06 MJPEG 스트림 경험을 확장해 양자화·ONNX/TensorRT·FastAPI/Docker 서빙을 구성합니다.'],
      ];
      cards.forEach(([t, slug, desc], i) => {
        const x = 100 + (i % 2) * 876;
        const y = 505 + Math.floor(i / 2) * 195;
        const c = card(el, { x, y, w: 844, h: 170, pad: 24 });
        c.style.background = 'rgba(255,255,255,.06)';
        c.style.borderColor = 'rgba(255,255,255,.14)';
        c.style.color = '#EEF1F8';
        c.innerHTML = `<div class="row" style="justify-content:space-between;align-items:center;margin-bottom:8px">
          <div class="h4" style="color:#fff">${t}</div>
          <code style="color:#4BE3A6;font-size:16px">${slug}</code>
        </div><div class="b2" style="color:#C7D2E8;font-size:20px;line-height:1.45">${desc}</div>`;
        A(c, 'up', 0.18 + i * 0.06, { dur: 0.38 });
      });

      const foot = UI.place(DECK.h('div', 'link-group', el), 100, 910, 1720);
      foot.innerHTML = codeLinkPill('doc', 'GitHub 저장소', '', true) + codeLinkPill('viz', '홈 포털로 돌아가기', 'index.html');
    },
  });
})();
