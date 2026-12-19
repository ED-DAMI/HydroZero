# HydroZero UX/UI design spec

**Owner:** Israe

**Gantt item:** Task 12 — Website UX/UI design
**Status:** Review-ready visual design; implemented in the Streamlit MVP. Team sign-off is still pending.

**Visual review artifact:** [Offline HydroZero mockup](ui/hydrozero-review-mockup.html) · [Desktop render](ui/hydrozero-review-desktop.png) · [Mobile render](ui/hydrozero-review-mobile.png)

The static mockup uses only local HTML/CSS and contains no real prediction or
dataset image. Its displayed `00427` and `58%` are illustrative, its controls
are intentionally inactive, and the upload limit matches the current app
(20 MB). Chrome device emulation rendered it at 1440×1400 and 390×2100. A
responsive sweep at widths 320, 360, 390, 640, 641, 720, 800, 840, 841, 920,
921, 1024, 1100, 1120, 1121, 1280, and 1440 px found no horizontal overflow.
This artifact is ready for team review, but no teammate approval has been
recorded yet.

## 1. Product goal

> **Superseded historical specification.** This document predates the Clear Water UI and
> the mandatory real-data policy. Its sample readings and preview figures are not project
> results and must not be copied into the running application. Current UI behavior is defined
> by `app/ui/` and the verified experiment records in `docs/cnn-multihead-aspect-ratio-results.md`.

Help an operator read a five-digit water meter quickly while making uncertainty visible and correction easy. The interface must never present a weak or missing model result as a confirmed reading. The meter value is a string, so leading zeros are always preserved (for example, `00427`).

The design differentiator is a **review-first reading experience**: show which digit positions need attention, let the operator correct the proposed value, and keep the original prediction visible for traceability. Confidence is a model signal, not a promise of correctness.

## 2. Primary user and success

The primary user is a technician or evaluator reviewing a single meter photo at a time. They should be able to:

1. choose or upload an image;
2. inspect the same image the model received;
3. understand the proposed five-digit reading and any uncertainty;
4. accept, correct, or reject the proposal;
5. see what happened to that reading during the current session.

Success means the user can identify a result that needs review without interpreting raw model output, and can correct it without losing the initial prediction.

## 3. Main screen layout

```text
┌ dark navy sidebar ┐  ┌ pale blue workspace ───────────────────────────────┐
│ 💧 HydroZero      │  │ HYDROZERO · LECTURE VÉRIFIABLE                    │
│ Model selector    │  │ Lecture du compteur d'eau                          │
│ Review threshold  │  │ Reconnaissance assistée · cinq chiffres            │
│ Attention maps    │  │                                                    │
│ Preview toggle    │  │ 1  Choisir une image                               │
│                  │  │ ┌ upload photo ─────────┐ ┌ choose example ─────┐ │
│                  │  │ └───────────────────────┴───────────────────────┘ │
│                  │  │                                                    │
│                  │  │ 2  Index proposé                                  │
│                  │  │ ┌ photo / empty state ┐ ┌ white result card ────┐ │
│                  │  │ │                     │ │ Index · CNN   À vérifier│ │
│                  │  │ │                     │ │ [ 0 ][ 0 ][ 4 ][ 2 ][7*]│ │
│                  │  │ │                     │ │ Score modèle · non cal. │ │
│                  │  │ └─────────────────────┘ └───────────────────────┘ │
│                  │  │       [ Confirmer ] [ Corriger l'index ] [ Nouvelle photo ]
│                  │  │                                                    │
│                  │  │ 3  Historique de la session                         │
└──────────────────┘  └────────────────────────────────────────────────────┘
```

The wheel card keeps all five positions visible and highlights only digits that fall below the experimental review threshold. The example value `00427` and any displayed `58%` in preview mode are explicitly fictitious. For real inference, show the model's raw score as uncalibrated until validation supports a calibrated confidence value.

### Hierarchy

- Keep the image and its reading side by side on wide screens; stack them on narrow screens.
- Make the five-digit proposal the strongest visual element after the page title.
- Give each digit its own visible position so a user can locate a suspected error. Do not render the reading as an unspaced number that could hide a leading zero.
- Place the decision state and next action beside the proposal, not in a detached alert.
- Keep technical diagnostics, model/version information, and timing in a collapsed “Détails” section.

## 4. Reading and review states

| State | What the user sees | Available action |
|---|---|---|
| No image | Upload area and supported formats | Choose file or example |
| Image selected | Preview, filename, and “Lancer la lecture” | Run inference or replace image |
| Processing | Progress indicator with “Analyse de l’image…” | Wait; prevent duplicate inference |
| Proposed, review suggested | Five digits, uncertain positions highlighted, “À vérifier” | Accept, correct, or reject |
| Proposed, no review flag | Five digits and “Lecture proposée” (never “garantie”) | Accept, correct, or reject |
| Accepted | Confirmed value and confirmation time for this session | Reopen correction if needed |
| Corrected | Corrected value plus original proposal in details | Save correction or undo before saving |
| Invalid image | Plain-language reason and recovery hint | Replace image |
| Model unavailable | Explain that no real prediction was made; never fabricate `00000` | Retry after model setup or inspect app status |
| Inference error | Short error message with a safe retry path; technical detail collapsed | Retry or replace image |

The labels “high/low confidence” and the review flag threshold must come from validation/calibration work. Until the threshold is measured, the UI should avoid a confident automatic accept state. If the model does not expose calibrated per-digit scores, use a cautious overall status and do not invent digit scores.

## 5. Correction and traceability

- Render exactly five digit inputs, each constrained to `0–9`; retain leading zeros.
- Keep the initial prediction immutable in the session record. A correction creates a separate corrected value.
- Before saving, show both values: “Proposition du modèle: 00427” and “Valeur corrigée: 00421”.
- Provide a clear cancel/undo path until the correction is saved.
- A session row should record image filename or session-local identifier, model status, proposed value, final value, decision (accepted/corrected/rejected), and timestamp. Do not persist uploaded images or identifiable data by default.
- Make it clear that this log belongs to the current demo session unless durable storage is deliberately implemented.

## 6. Visual system

Use a restrained technical palette with strong contrast and limited semantic color:

| Token | Use | Suggested value |
|---|---|---|
| Deep navy | Sidebar, headings, primary text, wheel background | `#0B2447` |
| Water teal | Primary actions and selected controls | `#0891B2` |
| Bright aqua | Accent gradient and progress bar | `#22D3EE` |
| Pale blue | Workspace background | `#F2F8FA` |
| Amber | Review-required badge and uncertain digit | `#D97706` on `#FFF3D6` |
| Green | Accepted state only | `#059669` |
| Red | Invalid/rejected/error state only | `#DC2626` |
| Slate | Secondary text and borders | `#5B7083` / `#DCE8EE` |

Use a clean sans-serif typeface, generous spacing, consistent card edges, and restrained shadows. Use color together with text and an icon or symbol; never make color the only indicator. The large reading should use tabular numerals or a monospaced face for stable digit alignment.

## 7. Interaction and accessibility rules

- Keyboard users can upload/select an image, run inference, move through correction digits, and activate every decision button.
- Give all controls visible labels; give the upload control, image preview, state messages, and digit fields accessible names.
- Announce processing completion, errors, and state changes to assistive technology where the framework permits.
- Maintain readable contrast and visible focus. Do not communicate uncertainty by color alone; label the digit and say why review is needed when that information is available.
- Preserve the original image aspect ratio and provide a zoom or open-original option rather than cropping the evidence silently.
- On small screens, stack image before result, keep actions reachable, and avoid horizontal scrolling for the five digits.

## 8. MVP scope and later enhancement

### MVP (Task 12 design, then Tasks 13–14 implementation/integration)

- One-image upload and provided example selection.
- Image preview and inference status.
- Five-character proposed reading with leading zeros intact.
- Honest model-unavailable, invalid-input, and inference-error states.
- Accept/correct/reject controls and a session-local validation log.
- Per-digit review styling only if the real inference output supports it.

### Follow-up after measured model results

- Calibrated uncertainty threshold selected on validation data.
- Risk-versus-coverage view showing how many readings are auto-accepted versus sent for review and the observed error rate for each policy.
- Error gallery grouped by blur, glare, occlusion, and other available image-quality tags.

These follow-ups are differentiators only if supported by measured outputs; avoid presenting simulated evaluation as real model performance.

## 9. Design acceptance checklist

- [ ] The design covers upload, inference, review, correction, acceptance, rejection, invalid input, missing model, and error states.
- [ ] Leading zeros remain visible through proposal, edit, and session history.
- [ ] Uncertain positions are identifiable without color alone.
- [ ] The initial model proposal remains traceable after correction.
- [ ] No placeholder value is displayed as a real prediction.
- [ ] Confidence and review thresholds are shown only when supported by pipeline output and validation evidence.
- [ ] The layout works at desktop and narrow-screen widths and supports keyboard navigation.
- [ ] All final user-facing labels are consistent in French for the project demo.

## 10. French UI copy

- Page title: **Lecture du compteur d'eau**
- Supporting line: **Reconnaissance assistée · chaque lecture reste vérifiable**
- Upload: **Déposer une image ici** / **Parcourir…** / **Charger un exemple**
- Run: **Lancer la lecture**
- Proposed state: **Lecture proposée**
- Review state: **À vérifier**
- Unavailable confidence: **Confiance par chiffre indisponible**
- Actions: **Accepter** / **Corriger** / **Rejeter cette lecture**
- Missing model: **Le modèle n'est pas chargé. Aucune lecture réelle n'a été produite.**
- Correction confirmation: **Valeur corrigée**
