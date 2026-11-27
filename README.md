# 🛣️ RoadGuard AI
### 🤖 Intelligent Road Damage Detection, Route Comparison & Community Reporting Platform

<p align="center">
  🚧 Detect • 📍 Locate • 📸 Report • 🗺️ Monitor
</p>

**🎓 Course:** SE331 — Software Engineering Capstone Project  
**🏛️ Department:** Department of Software Engineering  
**🏫 Institution:** Daffodil International University  
**🚀 Project Status:** 🟡 In development — first YOLOv8n model trained; preliminary validation results only

---

## 🌟 1. Project Overview

RoadGuard AI is a proposed web-based prototype that combines **Artificial Intelligence (AI), computer vision, Google Maps, and community-based road damage reporting**.

Community members submit road damage images and locations and receive AI-assisted predictions. Administrators review and verify reports. All verified and pending reports appear on a Google Maps view, where a traveller can enter a start point and a destination (for example from Daffodil, Mirpur) and **compare the alternative routes by the reported damage along each route** before travelling.

**Target area:** Dhaka city. **Prototype pilot:** a limited area such as Mirpur and around the Daffodil campus.

🎯 **Our mission:** Make road damage reporting more organized, accessible, and data-driven while keeping human verification at the center of the process.

> ⚠️ RoadGuard AI supports reporting and review. It does not replace professional road engineers or make official road repair decisions.

## 🚧 2. Problem Statement

Road damage, including potholes, cracks, and surface deterioration, affects road users and makes travel difficult. Traditional reporting may result in incomplete information, inconsistent categorization, duplicate reports, and little visibility into report progress. Travellers also have no easy way to learn about reported damage on the routes they can choose from.

💡 RoadGuard AI proposes one workflow that combines AI damage detection, location information, report management, administrator verification, and a route-condition check.

## 🎯 3. Project Objectives

- 📸 Develop a web-based prototype for community road damage reporting.
- 🤖 Train a computer-vision detection model (YOLOv8) that finds and classifies road damage and marks it with a bounding box.
- 📊 Display the predicted damage class, bounding box, and confidence score.
- 🗺️ Show reports on a Google Maps view and in a list.
- 🛣️ Let a user compare alternative routes by the reported damage near each route.
- 🛡️ Allow administrators to verify, reject, reclassify, and update report statuses.
- 🔄 Flag potential duplicate reports using geographic proximity and image similarity.
- 📈 Provide basic analytics by damage category, location, and status.
- 🖥️ Run the prototype on localhost, with the trained model hosted on Google Colab and connected through the team's own API.
- 💼 Define a business model describing value, customers, costs, and possible revenue.
- 🧪 Evaluate model performance and document errors, dataset limitations, and responsible AI considerations.

## ✨ 4. Core Features

### 👥 Community Reporting
- 📤 Submit a road image with GPS coordinates or a map-selected location.
- 📝 Add an optional description.
- ✅ Validate uploaded images and required information.
- 🆔 Receive a unique report ID and view report status.
- ➕ Start a report by selecting a point on the map.

### 🧠 AI-Powered Road Damage Detection
- 🖼️ Analyze a valid uploaded image with a trained YOLOv8n model.
- 🏷️ Return the damage class, bounding box, and confidence score for each detection.
- ⚠️ Present predictions as estimates requiring human review.

### 🗺️ Google Maps View
- 📍 Reports appear as colour-coded markers (by status or damage category) with a legend.
- 🔎 Open a marker to see the report details.

### 🛣️ Route Comparison
- 🚗 Enter a start point and a destination. The app asks Google Maps for alternative routes (usually 1–3; Google decides the number).
- 🔢 For each route, the app counts reports within a set distance and calculates a damage score. Verified and recent reports count more than pending or old ones.
- 🎨 Routes are drawn in different colours, with travel time, distance, and damage count, so the user can choose.
- ⚠️ The result reflects submitted reports only. A route with no reports is **not** proof that the road is undamaged.

### 📏 Severity Assessment — Conditional
Included only if reliable severity-labelled data and a validated model are available. Otherwise severity is assessed manually or omitted.

### 🛡️ Report Management
- 💾 Store report metadata, image references, predictions, timestamps, and statuses.
- 🛡️ Authorized administrators verify, reject, reclassify, and update reports.
- 📜 Maintain report-status history.

### 🔄 Potential Duplicate Detection
- 📌 Flag candidate duplicates using geographic-distance and image-similarity rules.
- 👨‍💻 Present them for administrator review.
- 🚫 Never automatically delete or reject a report solely because it is flagged.

### 📊 Analytics Dashboard
- 📈 Report counts by status and damage category, with filters where feasible.

## 🤖 5. AI and Computer-Vision Approach

The core AI task is **detecting and classifying road damage in uploaded images** with bounding boxes and confidence scores.

### 🔬 AI Workflow
1. 📚 Inspect the RDD2022 road-damage dataset (India subset) and verify its source, licence, categories, and annotation format.
2. 🧹 Convert annotations to YOLO format and separate training and validation data (a separate held-out test split is still to be created).
3. 🧠 Fine-tune YOLOv8n (Ultralytics, PyTorch) from pretrained weights on a Colab GPU.
4. 🧪 Evaluate with precision, recall, F1, mAP50, mAP50-95, and a confusion matrix.
5. 🔗 Serve the model through the team's API and integrate it into the reporting workflow.
6. 📝 Document performance, errors, and known limitations.

Duplicate detection may combine image embeddings or perceptual similarity with geographic-distance rules.

### 📊 Current Training Status (preliminary)

- **Data:** 7,713 training images; 3,785 have damage annotations (8,203 boxes, 10 classes) and were used. 3,921 images without annotated damage were not used yet, and 7 images have no XML file. The official test folder (1,959 images) has no labels.
- **Split:** 80% training (3,028) and 20% validation (757), seed 42.
- **Training:** YOLOv8n, image size 640, batch size 8, early stopping; stopped after 86 epochs (best at epoch 66, about 1.7 hours) on a Colab Tesla T4.

**Validation results (not final):**

| Precision | Recall | F1 | mAP50 | mAP50-95 |
|---|---|---|---|---|
| 0.411 | 0.484 | 0.445 | 0.401 | 0.181 |

Per class (mAP50): D20 0.613, D44 0.614, D40 0.438 (recall 0.420), D00 0.338. The classes D10, D11, D43, and D50 have under 20 validation examples, so their numbers are unreliable. Inference takes about 3.5 ms per image on the Colab GPU and about 200–240 ms on CPU.

**Known limitations**
- The validation set was also used to pick the best model, so results may be optimistic. A separate held-out test split is still needed.
- Images without damage were excluded, so the model may report damage on clean roads.
- The data is from India. Performance on Dhaka roads is untested and will be checked on local pilot images.
- Source, licence, and citation of the dataset still need to be verified.

### 🖥️ Deployment — Localhost + Colab Model API
- The web app, backend, and database run on **localhost**. No third-party hosted backend service is used.
- The trained model runs in **Google Colab** and is exposed through the team's own Flask/FastAPI API (via a tunnel such as ngrok). The local backend calls this API. The tunnel URL changes whenever the Colab session restarts.
- If the Colab API is unreachable, the report is saved as *AI prediction pending* and processed later. A local copy of the model is the demo fallback.

## 🔄 6. Proposed System Workflow

1. 👤 A user submits a road image and location.
2. ✅ The application validates the image and required information.
3. 🤖 The model (hosted on Colab, called through the team's API) returns damage classes, bounding boxes, and confidence scores.
4. 🆔 The application creates a report with a unique ID and the status **Pending Review**.
5. 💾 The report is stored and shown in the list and on the Google Maps view.
6. 🔄 The duplicate-check module may flag similar reports.
7. 🛡️ An administrator verifies or corrects the report and updates its status.
8. 📬 The user can track the report's status.
9. 🛣️ Another user compares routes on the map using the stored reports.

## 🧰 7. Tools and Technologies

| 🛠️ Area | 💻 Technology | 🎯 Purpose |
|---|---|---|
| Programming Language | Python | Application development and AI experiments |
| Web Interface | Streamlit | Reporting interface, admin pages, dashboard |
| Deep Learning | PyTorch with Ultralytics YOLOv8 | Train and run the damage detection model |
| Image Processing | OpenCV and Pillow | Image validation, preprocessing, visualization |
| Data Analysis | pandas, NumPy, scikit-learn | Dataset analysis and evaluation metrics |
| Mapping | Google Maps Platform (Maps JavaScript API, Directions); Leaflet as fallback | Report map, markers, route comparison |
| Model Hosting | Google Colab with Flask or FastAPI and a tunnel (e.g., ngrok) | Serve the trained model through the team's own API |
| Deployment | Localhost (Python backend, SQLite) | Run locally; no third-party hosted backend |
| Database | SQLite | Report metadata, predictions, status history |
| Charts | Plotly or Matplotlib | Analytics and evaluation charts |
| Version Control | Git and GitHub | Collaboration and source control |

📌 The team must confirm the dataset licence and the YOLO software licence before submission or any commercial use. The Google Maps API key will be restricted, and the current pricing and quota will be checked before use. The core prototype does not depend on a paid AI API.

## 🏗️ 8. System Architecture

- 🖥️ **Presentation layer:** report form, report list, Google Maps view with route comparison, administrator dashboard.
- ⚙️ **Application layer (localhost):** input validation, report creation, inference requests, duplicate-candidate check, route comparison, status workflow.
- 🧠 **AI layer:** YOLOv8n detector hosted on Google Colab and called through the team's API.
- 🗄️ **Data layer:** report metadata, image references, predictions, status history.
- 🧪 **Evaluation layer:** held-out test data, metrics, error analysis, functional test cases.

## 📋 9. Functional Requirements

- 🔐 **FR-01:** User registration, login, and role-based administrator access.
- 📤 **FR-02:** Submit a road damage report with an image, location, and optional description.
- ✅ **FR-03:** Validate image file types and file-size limits.
- 🤖 **FR-04:** Return detected damage classes with bounding boxes and confidence scores.
- 🔍 **FR-05:** Display the predicted bounding boxes on the submitted image.
- 🆔 **FR-06:** Create and store a report record with a unique ID.
- 🗺️ **FR-07:** Display reports in a list and as Google Maps markers when coordinates are available.
- 🛡️ **FR-08:** Let administrators verify, reject, reclassify, and update reports.
- 🔄 **FR-09:** Flag potential duplicate reports for human review.
- 📏 **FR-10:** Conditional severity classification if reliable labels and a validated model exist.
- 📍 **FR-11:** Let users track report status.
- 📊 **FR-12:** Display basic report analytics.
- 📜 **FR-13:** Maintain status history and the responsible administrator account.
- ⚠️ **FR-14:** Show a disclaimer that AI predictions are estimates.
- 🎨 **FR-15:** Show reports on a colour-coded Google Maps view with a legend and marker details.
- 🛣️ **FR-16:** Let a user enter a start point and destination, draw the route, and list reported damage near it, with a note that the result reflects submitted reports only.
- 🔀 **FR-17:** Request alternative routes, score each by the reported damage near it (verified and recent reports weigh more), and show travel time, distance, and damage count.
- ➕ **FR-18:** Let a user select a point on the map and start a report for that location.

## 🛡️ 10. AI and Non-Functional Requirements

- 🧪 Evaluate a baseline detection model (YOLOv8n) on held-out data not used for training or model selection.
- 📊 Report precision, recall, F1, mAP50, mAP50-95, a confusion matrix, and per-class results; consider class imbalance.
- 🔒 Prevent data leakage by separating training, validation, and test data before model selection.
- 💬 Display predictions as model estimates, not engineering conclusions.
- 📚 Document dataset source, licence, supported classes, splitting approach, and known limitations.
- ⚠️ Provide understandable validation and inference-error messages.
- 🔐 Require authentication for administrator-only actions.
- 🕵️ Minimize personal data exposure; provide permission-based or manual location selection.
- 🧩 Separate interface, report handling, AI inference, and data storage into maintainable modules.
- ⏱️ Measure inference time and test the main reporting workflow.
- 🧯 Handle failed predictions without discarding reports.
- 🔁 Record package versions, model configuration, and evaluation procedures for reproducibility.
- 🖥️ **Local deployment:** run on localhost without third-party hosted backend services, with documented setup.
- 🔌 **Colab model API:** serve the model from Colab through the team's API; if unreachable, save the report as *AI prediction pending*.

## 👥 11. Project Team

| 👤 Team Member | 🆔 Student ID | 🎯 Primary Responsibilities |
|---|---|---|
| Md Asif Hossen | 232-35-307 | AI/ML, dataset preparation, model training, evaluation, hosting the model on Colab with an API, AI limitation analysis |
| Tahsin Jubayer | 232-35-370 | Web interface, report workflow, database, Google Maps view and route comparison, admin pages, local backend, AI integration support |
| Tasfia Tasnim Nidi | 232-35-474 | Requirements review, UI/UX feedback, test cases, testing coordination, documentation review, business model drafting, presentation preparation |

🤝 All members contribute to integration, debugging, ethical review, final documentation, and demonstration.  
👨‍🏫 **Mentor:** Md. Rashedul Alam, Lecturer, Department of Software Engineering, Daffodil International University

## 🗓️ 12. Project Timeline and Work Plan

| 🏁 Milestone | 📅 Schedule | 📦 Planned Deliverable | Status |
|---|---|---|---|
| M1 — Requirements | Week 1 | Approved scope, requirement checklist, business model outline | Planned |
| M2 — Dataset Preparation | Weeks 2–3 | Dataset documentation, data splits, preprocessing notes, local Mirpur test images | Started |
| M3 — AI Baseline | Weeks 4–5 | Baseline model (YOLOv8n) and experiment log | Trained |
| M4 — Model Evaluation | Week 6 | Evaluation on a held-out test set, confusion matrix, error analysis | Started |
| M5 — Core Application | Weeks 7–8 | Report submission and retrieval, local backend | Planned |
| M6 — Map and Admin | Week 9 | Google Maps markers, route comparison, admin status management | Planned |
| M7 — AI Integration | Week 10 | Model API on Colab connected to the app, duplicate checking where feasible | Planned |
| M8 — Testing | Week 11 | Test report, bug list, evidence screenshots | Planned |
| M9 — Final Demonstration | Week 12 | Working prototype, final documentation, demo slides, demo video | Planned |

## ⚖️ 13. Ethical, Legal, and Social Considerations

- 📜 Follow dataset licence and attribution requirements.
- 🔏 Collect only necessary personal information.
- 📍 Request permission before accessing device location and provide manual location selection.
- 👤 Avoid publicly displaying unnecessary reporter contact details.
- 🖼️ Avoid exposing faces and number plates in uploaded or locally collected images.
- 🧑‍⚖️ Keep AI predictions separate from administrator-verified results.
- 🌦️ Consider bias related to road types, lighting, weather, and geographic regions.
- 🗺️ A route with no reported damage must not be presented as safe. Show each report's date and verification status.
- 🗺️ Follow the Google Maps Platform terms, keep the API key restricted, and show the required attribution.
- 🚧 Do not present AI outputs as proof of legal responsibility, road safety, or official repair priority.

## ⚠️ 14. Risks and Limitations

- 🌍 The dataset is from India and may not represent Dhaka roads.
- 📉 Detection is weak for some classes (pothole recall about 0.42), and several classes have few examples.
- 📊 The validation set was also used to pick the model, and no labelled test set exists yet.
- 📷 Poor image quality can reduce reliability.
- 📏 AI severity classification requires reliable severity labels.
- 🔄 Duplicate detection may produce false positives or miss genuine duplicates.
- 🔌 Colab sessions time out and tunnel URLs change, so the model API may be unavailable.
- 💳 The Google Maps key, quota, or pricing may limit the map.
- 📭 Few reports in the pilot area make the route comparison look empty.
- 🛣️ Users may wrongly assume a road without reports is in good condition.
- ⏳ Limited time or computing resources may restrict optional features.
- 🚫 RoadGuard AI will not automatically repair roads, dispatch contractors, guarantee detection of every defect, measure pothole depth from one ordinary image, predict accidents, or make official repair-priority decisions.

## 💼 15. Business Model (Proposed, Not Validated)

RoadGuard AI is an academic prototype and earns no revenue. The model below is a proposal. No market size, price, or income figure is claimed.

| Block | RoadGuard AI (proposed) |
|---|---|
| Customer segments | Citizens and travellers; Dhaka North and South City Corporations and other road-maintenance authorities (potential); possible navigation, logistics, or insurance organizations |
| Value propositions | Organized, verified damage reports; a map that compares routes by reported damage; less manual sorting for administrators; status tracking |
| Channels | Web app (localhost prototype); campus and community demos; presentations to local authorities |
| Revenue streams | Pilot or subscription dashboard for authorities; anonymised aggregated reports; route-condition data feed; grants, sponsorship, or CSR support. Free reporting for citizens |
| Key resources and activities | Trained model, dataset (licence permitting), Google Maps access, Colab compute; training, development, verification, privacy checks |
| Key partners | Road-maintenance authorities (no formal partnership assumed), the university, dataset and map providers |
| Cost structure | Team time, Colab/GPU, Google Maps usage, storage, moderation, maintenance |

**Validation plan:** run a small pilot in Mirpur and around the Daffodil campus; measure reports, the share verified, local-image accuracy, and feedback; talk to a local road office if possible.  
**Limitations:** no partner exists yet; the dataset licence, the YOLO software licence, and Google Maps terms may restrict commercial use; localhost with Colab suits demos, not a public service.

## 🔮 16. Future Work

- 🛣️ Build a permission-based local road-image dataset and evaluate the model on it.
- 🎯 Improve severity assessment using consistently labelled data.
- 🌆 Extend coverage from the Mirpur pilot to other Dhaka areas, then other cities.
- ☁️ Move from localhost to a hosted deployment once a licensed option is available.
- 📱 Develop a mobile-friendly or offline-capable reporting workflow.
- 🔥 Explore hotspot analysis when enough verified reports exist.
- 🏛️ Explore authorized integration with road-maintenance organizations.

## 🚀 17. Project Status

🟡 RoadGuard AI is an academic project in development. The dataset has been prepared and a first YOLOv8n model has been trained. The reported results are preliminary validation results. The held-out test evaluation, the application, the Google Maps route comparison, and the Colab API are still to be built and tested.

## 📚 18. References

- 📖 Arya, D., et al. *RDD2022: A multi-national image dataset for automatic road damage detection* (India subset used). Confirm authors, venue, URL, licence, and access date before submission.
- 🧠 Ultralytics YOLOv8 documentation and licence.
- 📘 PyTorch official documentation.
- 🖼️ OpenCV and Pillow documentation.
- 🗺️ Google Maps Platform documentation (Maps JavaScript API and Directions), terms of service, and pricing; Leaflet documentation if used as the fallback.
- ☁️ Google Colab documentation, Flask or FastAPI documentation, and the documentation of the tunnelling tool used.

Only verified sources actually used by the team should remain in the final list.

---

🛣️ **RoadGuard AI** · 🎓 SE331 Software Engineering Capstone Project · 🏫 Daffodil International University

---

<p align="center">
  🛣️ <strong>RoadGuard AI</strong><br/>
  🎓 SE331 Software Engineering Capstone Project<br/>
  🏫 Daffodil International University
</p>
