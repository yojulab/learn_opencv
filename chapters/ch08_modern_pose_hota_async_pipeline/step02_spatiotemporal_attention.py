"""Ch05 Step 02: 소프트맥스 시공간 어텐션(Spatio-Temporal Attention) 기반 낙상 핵심 프레임 자동 요약.

기능 목적:
    수십 프레임 이상의 장시간 영상에서 모든 프레임을 동일하게 관제하면 알람 피로도가 높아집니다.
    프레임별 자세 위험도 시퀀스에 온도 스케일링된 소프트맥스 어텐션 가중치를 산출하여
    낙상(Fall)이 실제로 발생한 핵심 프레임을 자동 추출·요약합니다.

핵심 수식/원리:
    1. 프레임 위험도 로짓 (Risk Score):
       s_t = 0.35 * min(1, AR_t / 1.8) + 0.40 * min(1, tilt_t / 75) + 0.25 * min(1, vel_t / 20)
    2. 온도 스케일링 소프트맥스 어텐션 (Temperature-Scaled Softmax):
       z_t = s_t / tau   (tau = 0.25 -> 4.0 * s_t, 작은 온도일수록 위험 프레임에 집중)
       alpha_t = exp(z_t - max(z)) / sum_k exp(z_k - max(z))
       sum_t(alpha_t) = 1.0
    3. 키프레임 요약:
       Top-K 어텐션 가중치 프레임과 낙상 구간(action == "fall") 집중도(Attention Mass) 검증

기존 파일과의 연결점:
    - `02_expert.py`의 `_spatio_temporal_attention_weights()`를 온도 파라미터 비교 및 Top-K 요약까지 확장했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.cv_backend import plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_worker_keypoints_seq


def compute_frame_risk_score(item: dict) -> float:
    """종횡비, 몸통 기울기, 하강 속도로부터 [0, 1] 범위의 자세 위험도를 계산합니다."""
    return float(
        0.35 * min(1.0, float(item["aspect_ratio"]) / 1.8)
        + 0.40 * min(1.0, float(item["torso_tilt_deg"]) / 75.0)
        + 0.25 * min(1.0, max(0.0, float(item["drop_velocity"])) / 20.0)
    )


def softmax_temporal_attention(scores: list[float], temperature: float = 0.25) -> np.ndarray:
    """오버플로우 방지 max-shift를 적용한 온도 스케일링 소프트맥스 어텐션 가중치를 반환합니다."""
    arr = np.asarray(scores, dtype=np.float64) / max(1e-6, temperature)
    shifted = arr - np.max(arr)
    exp = np.exp(shifted)
    return exp / np.sum(exp)


def run_step() -> dict:
    """온도 파라미터(tau=0.25 vs 1.0)에 따른 시공간 어텐션 집중도와 Top-5 키프레임을 요약합니다."""
    seed_everything(42)
    data = load_worker_keypoints_seq()
    seq = data["sequence"]

    with measure_latency("step02_spatiotemporal_attention") as timer:
        # [1단계] 프레임별 자세 위험도 시퀀스 계산
        scores = [compute_frame_risk_score(item) for item in seq]

        # [2단계] 기본 온도(tau=0.25, sharp) vs 고온(tau=1.0, smooth) 어텐션 분포 비교
        w_sharp = softmax_temporal_attention(scores, temperature=0.25)
        w_smooth = softmax_temporal_attention(scores, temperature=1.0)

        # [3단계] Top-5 키프레임 추출 및 실제 fall 구간(action_gt == "fall") 집중 가중치 합 산출
        top_indices = np.argsort(-w_sharp)[:5].tolist()
        top5_summary = [
            {
                "frame_idx": int(seq[idx]["frame_idx"]),
                "action_gt": str(seq[idx]["action_gt"]),
                "risk_score": round(scores[idx], 4),
                "attention_weight": round(float(w_sharp[idx]), 5),
            }
            for idx in top_indices
        ]

        fall_mask = np.array([item["action_gt"] == "fall" for item in seq], dtype=bool)
        fall_mass_sharp = float(np.sum(w_sharp[fall_mask]))
        fall_mass_smooth = float(np.sum(w_smooth[fall_mask]))
        peak_idx = int(np.argmax(w_sharp))

        # [4단계] 프레임별 위험도, 온도별(tau=0.25 vs 1.0) 어텐션 가중치 및 낙상 구간 집중도 시각화
        out_path = plot_and_show_panels(
            [
                {"title": "Frame Risk Score", "y": scores, "kind": "line"},
                {"title": "Attention (tau=0.25)", "y": [float(x) for x in w_sharp], "kind": "bar"},
                {"title": "Attention (tau=1.0)", "y": [float(x) for x in w_smooth], "kind": "bar"},
                {
                    "title": "Fall Segment Attn Mass",
                    "y": [round(fall_mass_sharp, 4), round(fall_mass_smooth, 4)],
                    "x": ["tau=0.25", "tau=1.0"],
                    "kind": "bar",
                },
            ],
            "ch08_step02_attention_summary.png",
            suptitle="Ch08 Step02: Spatio-Temporal Attention Keyframes",
        )

    return {
        "step": "step02",
        "feature": "spatiotemporal_attention",
        "num_frames": len(seq),
        "attention_sum": round(float(np.sum(w_sharp)), 6),
        "peak_frame_idx": int(seq[peak_idx]["frame_idx"]),
        "peak_attention_weight": round(float(w_sharp[peak_idx]), 5),
        "fall_segment_attention_mass": round(fall_mass_sharp, 4),
        "fall_mass_tau_1_0": round(fall_mass_smooth, 4),
        "top5_key_frames": top5_summary,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch05 Step02: Spatio-Temporal Attention Summary", run_step())
