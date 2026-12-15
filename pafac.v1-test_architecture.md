# /pafac.v1-test — Đặc tả kiến trúc

Pipeline nghiên cứu tự động **chỉ dùng Claude Code**. Đầu vào là paper và yêu cầu của bạn, đầu ra là paper journal đã qua review.

**Tình trạng:** bản để build và chạy thử ngay. Build bằng file `build-pafac-v1-test.md`.
**Sơ đồ:** `pafac.v1-test_architecture.png`
**Lệnh trong Claude Code:** `/pafac`. Tên skill trong Claude Code chỉ nhận chữ thường, số và gạch ngang, nên phiên bản `v1-test` được ghi trong file cấu hình, không nằm trong tên lệnh.

---

## 1. Tóm tắt

- **9 agent, tất cả là Claude subagent.** Hai vai trước đây là Codex (I2 phản biện ý tưởng, R1 reviewer chính) chạy bằng **model khác: Fable 5.2**. 7 agent còn lại chạy Opus 5.5. Bên phê bình dùng model khác bên tạo ra sản phẩm, để đỡ cảnh các agent tự đồng ý với nhau.
- **2 điểm bạn quyết:** G2 (chọn ý tưởng) và G3 (sau khi có kết quả). Stage 1 tự chạy sang Stage 2, không dừng.
- **Orchestrator** là phiên Claude Code chính, chạy skill `/pafac`. Nó gọi subagent, kiểm tra file, giữ trạng thái và hỏi bạn ở các gate.

| Agent | Stage | Model | Vai trò |
|---|---|---|---|
| L1 | 1 | Opus 5.5 | Reader: tìm, đọc paper, trích evidence |
| L2 | 1 | Opus 5.5 | Analyst: tổng hợp, kiểm chéo evidence, trích eval protocol, tạo domain pack |
| I1 | 2 | Opus 5.5 | Đề xuất ý tưởng, ưu tiên novelty |
| I2 | 2 | **Fable 5.2** | Phản biện: khả thi, prior art; viết task.md sau G2 |
| I3 | 2 | Opus 5.5 | Ý nghĩa: bám gap, problem, finding |
| E | 3 | Opus 5.5 | Experimenter: setup, chạy, phân tích |
| W | 4 | Opus 5.5 | Writer |
| R1 | 4 | **Fable 5.2** | Reviewer chính: kiểm số liệu, audit code, gộp ý kiến, chấm điểm |
| R2 | 4 | Opus 5.5 | Reviewer: lập luận, novelty, văn phong |

## 2. Đầu vào

| File / thư mục | Bắt buộc | Ghi chú |
|---|---|---|
| keywords | có | `/pafac start <keywords>`, hoặc dòng `Keywords:` trong `requirements.md` rồi chỉ cần `/pafac start` |
| `papers/` | không | Seed PDF. Có thì dựa vào đây; không có thì tự chọn (mục 4.1) |
| `requirements.md` | không (nên có) | Yêu cầu, nhắc nhở thêm. **Mọi agent đều đọc** |
| `dataset/` | không | Dataset nếu cần |
| `env/` | không | Setup môi trường: environment.yml, requirements.txt, Dockerfile hoặc setup.md |

## 3. Luồng chạy

### Setup (orchestrator)
Tạo `runs/<slug>/`, chép đầu vào, khởi tạo `state.json`. Cấu hình phần cứng và ngân sách: 1× RTX 3080 Ti 12 GB, 24 GPU-h cho mỗi ý tưởng, và một trần GPU-h cho cả run.

### Stage 1 · Literature (tự chạy, không dừng)
- **L1 (Reader):** tìm qua OpenAlex, arXiv, Semantic Scholar và đọc seed PDF. Trích evidence kèm vị trí (trang, bảng).
- **L2 (Analyst):** tổng hợp và kiểm chéo từng claim với evidence. Trích eval protocol. Tạo domain pack từ literature.
- **Kiểm tra chất lượng tự động** (không phải gate): đủ số paper đã verify, và claim nào cũng có evidence. Chưa đạt thì L1 tìm thêm **1 lần**.
- **Đầu ra:**
  - `literature_review.md` để bạn đọc, gồm Findings, Research gaps, New problems và Problems tự phát hiện. Mỗi ý có evidence và giải thích vì sao evidence đó ủng hộ ý.
  - Các file máy đọc: `refs.bib` (đã verify), `evidence.jsonl`, `eval_protocols.json`, `domain_pack.md`.

### Stage 2 · Ideas (tranh luận tối đa 1 giờ)
- I1, I2 (Fable 5.2) và I3 tranh luận theo vòng qua `debate_log.md`: đề xuất, xào nấu, phản biện, và cùng chấm điểm mọi ý tưởng mỗi vòng.
- **Luật:** mỗi vòng bắt buộc có phản biện. I2 phải tấn công mọi ý tưởng đang ở top (tính khả thi, prior art).
- **Dừng khi:** hết 1 giờ, hoặc top ý tưởng không đổi trong 2 vòng liền.
- **Đầu ra:** `ideas_ranked.md`, gồm top ý tưởng; điểm khả thi, novelty và ý nghĩa; lập luận ủng hộ và phản đối; protocol đề xuất; ước tính GPU-h.

### G2 · Bạn quyết
1. Bạn chọn ý tưởng.
2. I2 viết `task.md`, dùng protocol của baseline mạnh nhất (mục 4.2), và bạn duyệt.
3. task.md bị đóng băng thành `task_v1.md` kèm hash.

### Stage 3 · Experiment (1 agent)
- **E, chế độ setup:**
  - kiểm tra GPU; đọc `env/` và `dataset/`; niêm phong tập test;
  - chạy lại baseline (tự cài theo mô tả trong bài nếu không có code), cùng method và ablations;
  - viết harness đánh giá theo protocol, có unit test, rồi khoá hash;
  - chạy thử để ước tính GPU-h.
- **Tự chọn cấu hình:** E tự chọn cấu hình hợp phần cứng. Mọi lựa chọn và mọi chỗ lệch khỏi task.md đều ghi vào report. Chỗ lệch nào làm đổi giả thuyết thì **dừng**: I2 viết lại task, bạn duyệt lại ở G2 thành `task_v2`.
- **3w:** queue chạy nền, chỉ trên tập validation: baseline + method + ablations × 3 seeds. Run nào lỗi được chạy lại 1 lần. Resume an toàn (kiểm tra cả pid lẫn thời điểm bắt đầu).
- **E, chế độ analyze:** tính mean ± std, bootstrap CI, Holm, rồi kết luận về giả thuyết.
- **Đầu ra:** `results.json`, `report.md` (kết quả và ý nghĩa của từng kết quả, có mục "Lựa chọn và lý do"), `figs/`.

### G3 · Bạn quyết
| Lựa chọn | Đi đâu |
|---|---|
| Viết paper (chọn venue) | 3t rồi Stage 4 |
| Thêm thí nghiệm | Quay lại E, chỉ chạy trên validation |
| Ý tưởng khác | Quay lại G2 |
| Dừng | Kết thúc |

### 3t · Đánh giá test (orchestrator)
Chạy `eval_test.py` **đúng 1 lần**, và chỉ khi bạn chọn viết paper. Ý tưởng bị bỏ thì không bao giờ chạm vào tập test.

### Stage 4 · Paper (review 3 vòng)
- **W (Writer):**
  - viết theo thứ tự outline → từng section → abstract;
  - số liệu chỉ lấy qua macro trong `numbers.tex`, sinh tự động từ results;
  - chỉ cite key có trong refs.bib đã verify;
  - luôn có đoạn công bố dùng AI;
  - compile ra PDF.
- **Mỗi vòng review:**
  1. R2 (Opus 5.5) review độc lập: lập luận, novelty, văn phong.
  2. R1 (Fable 5.2) kiểm số liệu với results.json, audit code, gộp ý kiến của R2, chấm rubric và phân loại từng yêu cầu.
- **Xử lý yêu cầu theo loại:**

| Loại yêu cầu | Xử lý |
|---|---|
| Viết / phân tích | W sửa, sang vòng sau |
| Thí nghiệm | Quay lại E. **Tối đa 2 lần** |
| Ý tưởng / literature | Làm lại từ Stage 1, đi tiếp qua G2. **Tối đa 1 lần** |

- Sau mỗi lần quay lại, review **chạy lại đủ 3 vòng từ đầu**.
- Hết lượt quay lại mà vẫn còn yêu cầu lớn thì kết thúc, ghi rõ trong mục "việc còn mở".
- **Đầu ra:**
  - `review_history.md` (toàn bộ các vòng);
  - scorecard: rubric 1–10 cho novelty, soundness, clarity, significance, reproducibility, overall, kèm quyết định accept / minor / major / reject;
  - gợi ý journal và conference (chỉ để tham khảo).

### Done
main.pdf · scorecard · gợi ý venue · GPU-h đã dùng · việc còn mở.

## 4. Nguyên tắc đã chốt

### 4.1 Chọn paper khi không có seed
- Chỉ lấy bài **trong 3 năm gần nhất**.
- **Venue:** journal xếp theo SJR (Q1 trước), conference xếp theo CORE (A*/A).
- **Citation:** dùng số cite mỗi năm, không dùng tổng cite.
- **Số lượng:** lấy 5 bài đầu để trích protocol, gắn nhãn "tự chọn".

### 4.2 Đánh giá (evaluation)
- **Nguồn protocol:** lấy từ seed paper của bạn. Không có seed thì lấy từ các bài tự chọn.
- **Chọn protocol:** dùng protocol của bài có **baseline mạnh nhất**, và chỉ so trong cùng nhóm (dataset, cách chia split, metric). **Không** đòi bài phải có code công khai. Bạn duyệt ở G2.
- **Số dùng để so sánh là số do pipeline tự chạy.** Đối thủ là baseline chạy lại với cùng harness và cùng seed. Con số trong bài gốc chỉ để chọn baseline và đặt cạnh cho minh bạch. Không đặt cảnh báo khi lệch số.
- **Paper ghi cả hai con số** (bài gốc báo cáo / mình chạy lại) và mô tả cách cài lại baseline.
- **Harness được kiểm chứng** bằng unit test với dữ liệu giả, dùng hàm chuẩn (sklearn...), và đối chiếu script chính thức của dataset nếu có.
- **"Niêm phong test" theo từng domain:** mỗi protocol tự khai báo phần nào được giữ riêng (tập test, kịch bản tấn công chưa dùng, tập prompt...). Luật chung: chỉ đánh giá sau G3. Mỗi lần đánh giá lại (do review đẩy quay lại: thí nghiệm lại hoặc đổi ý tưởng) đều được đếm và ghi vào paper.
- **Thống kê:** theo quy ước của ngành, tối thiểu mean ± std qua 3 seed. Bootstrap CI và Holm để ở phụ lục.

### 4.3 Domain pack
L2 tự tạo `domain_pack.md` từ literature, mỗi ý có evidence. Nội dung: dataset chuẩn, cách chia split, metric và định nghĩa, baseline điển hình, chuẩn báo cáo, threat model và đạo đức (ví dụ responsible disclosure với security), thuật ngữ, venue và scope của venue. Mọi agent sau Stage 1 đều đọc file này.

### 4.4 Luật toàn cục
- task.md bị đóng băng sau G2. Mở lại phải lên phiên bản mới, có lý do trong `decisions.log`.
- Có trần GPU-h cho cả run. Orchestrator kiểm tra trước mỗi lần chạy.
- Giới hạn quay lại: đổi ý tưởng tối đa 1 lần, thí nghiệm lại tối đa 2 lần.
- Quyền hạn:
  - reviewer chỉ đọc, và chỉ được ghi vào `review/`;
  - E không được đọc thư mục test đã niêm phong;
  - các agent ý tưởng không được ghi code.
- Không bao giờ kill tiến trình mà pipeline không tạo ra.

## 5. Bản đồ skill

| Agent | Skill |
|---|---|
| Tất cả | `pafac-contract`, `evidence-citation` |
| L1 | `lit-search`, `pdf-extract` |
| L2 | `lit-synthesis`, `ref-verify`, `eval-protocol-extract`, `domain-pack`, `lit-quality-check` |
| I1, I2, I3 | `debate-protocol`, `idea-rubric` |
| I2 | thêm `novelty-check`, `compute-estimate`, `task-spec` |
| E | `env-setup`, `baseline-reimpl`, `eval-harness`, `experiment-runner`, `stats-report` |
| W | `paper-writing`, `latex-build` |
| R1 | `review-rubric`, `number-audit`, `venue-match` |
| R2 | `review-rubric` |
| Orchestrator | `pafac` |

Việc nào có đáp án chắc chắn thì làm bằng script trong skill, không để LLM phán đoán: verify trích dẫn, so số liệu, kiểm tra schema, sổ GPU-h, khoá hash, chạy test một lần.

## 6. Cấu hình (`.claude/pafac/config.yaml`)

| Khoá | Mặc định | Ý nghĩa |
|---|---|---|
| `version` | `v1-test` | |
| `hardware.gpu` / `vram_gb` | RTX 3080 Ti / 12 | |
| `budget.gpu_hours_per_idea` | 24 | Critic dùng để chấm tính khả thi |
| `budget.gpu_hours_run_cap` | 48 | Trần cho cả run, gồm mọi lần quay lại (**giả định, bạn đổi được**) |
| `experiment.seeds` | 3 | |
| `lit.window_years` / `auto_top_k` | 3 / 5 | |
| `lit.min_verified_papers` | 15 | Ngưỡng kiểm tra chất lượng Stage 1 |
| `debate.time_cap_min` / `stable_rounds` / `max_rounds` | 60 / 2 / 10 | |
| `loops.max_idea_changes` / `max_reexperiments` | 1 / 2 | |
| `review.rounds` / `restart_after_loop` | 3 / true | |
| `models.producer` / `models.critic` | `claude-opus-5-5` / `claude-fable-5-2` | Critic = I2, R1 |
| `report_language` | en | Ngôn ngữ của literature_review.md, ideas_ranked.md, report.md. Đặt `vi` nếu muốn đọc tiếng Việt |

Các con số mặc định là để bắt đầu. Bạn sửa trong file cấu hình, không phải sửa code.

## 7. Cấu trúc file của một run

```
runs/<slug>/
  00_input.md  state.json  decisions.log  gpu_hours.tsv
  inputs/ (papers/ requirements.md dataset/ env/)
  01_lit/  papers.jsonl  evidence.jsonl  refs.bib  refs_rejected.md
           literature_review.md  eval_protocols.json  domain_pack.md  quality.json
  02_ideas/ debate/round_XX_<agent>.md  debate_log.md  ideas_state.json  ideas_ranked.md
  03_exp/  task_v1.md (+ .sha256)  setup.json  code/  logs/  results.json  report.md  figs/
  sealed/  (tập test niêm phong, chỉ eval_test.py đọc)
  04_paper/ main.tex  numbers.tex  refs.bib  main.pdf
  review/  cycle_<c>/round_<n>/ (r2.md, r2.json, r1.json, meta.json)
           scorecard.json  venue.md  review_history.md
  FINAL_REPORT.md
```

## 8. Khác biệt với bản dev

| | v1-test (bản này) | v1-dev |
|---|---|---|
| I2, R1 | Claude subagent, model Fable 5.2 | Codex (`codex exec`) |
| Các agent còn lại | Claude, model Opus 5.5 | Claude |
| Phụ thuộc ngoài | không có | Codex CLI + tài khoản OpenAI |
| Mọi thứ khác | giống nhau | giống nhau |

Khi đã cài Codex, chuyển sang v1-dev chỉ cần thay hai agent `pafac-idea-critic` và `pafac-reviewer-lead` bằng bước gọi `codex exec`. Skill, schema và script giữ nguyên.
