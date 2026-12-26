# Which OpenAI model returns a usable desktop decision fastest?

I timed the two clients the owner console actually uses. The VPS sent the production crop tool to OpenAI. The Mac ran its usual signed-in planner with its complete desktop instruction and decision schema. [Individual timings, rankings and deployment checks](results.json) · [Recompute the rankings with Python](score.py)

## VPS

| Model and tier | Structured evidence | Explicit image crop | All turns, median | Correct timed calls |
| --- | ---: | ---: | ---: | ---: |
| gpt-6.2-sol / ultrafast | 690 ms | 694 ms | 690 ms | 24/24 |
| gpt-6.1-terra / fast | 1012 ms | 1008 ms | 1008 ms | 24/24 |

Both inputs ask for the exact bounds of the blue box. The structured version labels two rectangles. The 160 × 80 PNG supplies their colors visually. The model must return one `request_crop` with all four correct coordinates. Requests use high reasoning effort as in the ordinary VPS adapter. The clock spans the HTTP request and complete function response on a warm connection. No requested tool was dispatched.

Each of three comparisons shuffled the request order, screened the candidates once per input and repeated the eligible finalists four times per input. Ranking within a comparison equally weights the two input medians. The table pools only repeated trials. It excludes screening and the final deployment check. Sol Ultrafast led all three comparisons. Compared with the previous VPS profile, its pooled median fell by **32%**.

The provider rejected Ultrafast for GPT‑6.1 Terra. In the third comparison, GPT‑5.6 Terra Fast also qualified. Its balanced result was **865 ms**. GPT‑OSS‑20B accepts text and the VPS account listed neither open-weight GPT‑OSS model. [GPT‑OSS model card](https://developers.openai.com/api/docs/models/gpt-oss-20b) · [Ultrafast service tier](https://developers.openai.com/api/docs/guides/ultrafast-mode)

## Mac owner console

The Mac uses a signed-in command-line client. In the final comparison its fastest eligible median was **2.79 s** with **gpt-5.6-terra / fast**. Its original GPT‑6.2 Sol Fast profile measured **5.75 s** in the same comparison. The four winning-profile calls ranged from 2.46 to 11.45 s. Each measurement includes starting the client, receiving a structured decision and exiting.

| Signed-in model, Fast tier | Timed calls | Median |
| --- | ---: | ---: |
| gpt-5.6-terra | 4 | 2.79 s |
| gpt-6.2-sol | 4 | 5.75 s |
| gpt-6.1-terra | 4 | 5.85 s |
| gpt-5.6-luna | 4 | 9.15 s |

The planner received synthetic observations with three printed rows. The success check required the completed decision to select `done` and contain the requested word, with no tool use. Four different words were used in repeated trials. The follow-up included both general-purpose Terra versions. An ineligible or incomplete model profile has no place in the table. Individual requests varied substantially. VPS and Mac measurements involve different clients, tasks and reasoning settings.

## Deployment check

The running VPS retained the new selection after the dashboard service restarted. Through the deployed Responses adapter, the provider returned the selected model and tier and the correct blue-box bounds. The Mac dashboard reported its configured model after restart, a fresh signed-in session reported the selected model and priority tier, and the actual planner returned the correct word from a new test observation. The contest notebook runs offline on Kaggle.
