#!/usr/bin/env bash
# =============================================================================
# HydroZero - creation automatique du backlog GitHub (24 taches, 4 semaines)
# Necessite : GitHub CLI (gh) + `gh auth login` deja effectue.
#
# Utilisation :
#   chmod +x hydrozero_create_issues.sh
#   DRY_RUN=1 ./hydrozero_create_issues.sh          # simulation (rien n'est cree)
#   ./hydrozero_create_issues.sh                    # depot courant
#   REPO=mon-org/hydrozero ./hydrozero_create_issues.sh
#
# Variables optionnelles :
#   REPO           owner/repo (sinon : depot du dossier courant)
#   START_DATE     lundi de la semaine 1, ex. 2026-01-12 (ajoute des echeances aux milestones)
#   GH_MOHAMED / GH_ISRAE / GH_ASMAE / GH_WALID   pseudos GitHub pour l'assignation
# =============================================================================
set -eo pipefail

REPO="${REPO:-}"
DRY_RUN="${DRY_RUN:-0}"
START_DATE="${START_DATE:-}"
GH_MOHAMED="${GH_MOHAMED:-}"
GH_ISRAE="${GH_ISRAE:-}"
GH_ASMAE="${GH_ASMAE:-}"
GH_WALID="${GH_WALID:-}"

if [ "$DRY_RUN" != "1" ]; then
  command -v gh >/dev/null 2>&1 || { echo "gh (GitHub CLI) est introuvable."; exit 1; }
  gh auth status >/dev/null 2>&1 || { echo "Faites d'abord : gh auth login"; exit 1; }
fi

REPO_FLAG=""
API_REPO=":owner/:repo"
if [ -n "$REPO" ]; then REPO_FLAG="--repo $REPO"; API_REPO="$REPO"; fi

run() {
  if [ "$DRY_RUN" = "1" ]; then
    printf '[dry-run] '; printf '%q ' "$@"; printf '\n'
  else
    "$@"
  fi
}

# ----------------------------------------------------------------------------
# 1. LABELS (phases du Gantt + proprietaires)
# ----------------------------------------------------------------------------
echo "==> Creation des labels"
make_label() { run gh label create "$1" --color "$2" --description "$3" --force $REPO_FLAG; }

make_label "phase:setup"      "4B5563" "Setup & planning"
make_label "phase:data"       "0F766E" "Data preparation"
make_label "phase:model"      "1D4ED8" "Model development"
make_label "phase:evaluation" "C2410C" "Evaluation & analysis"
make_label "phase:website"    "6D28D9" "Website & documentation"
make_label "phase:final"      "111827" "Finalization"

make_label "owner:mohamed"  "0E8A16" "Mohamed - Technical Development Lead"
make_label "owner:israe"    "FBCA04" "Israe - Product, UI/UX & Documentation Lead"
make_label "owner:asmae"    "D93F0B" "Asmae - Data & Testing Lead"
make_label "owner:walid"    "0052CC" "Walid - Research & Evaluation Lead"
make_label "owner:all-team" "BFD4F2" "Whole team"

# ----------------------------------------------------------------------------
# 2. MILESTONES (Week 1 .. Week 4)
# ----------------------------------------------------------------------------
echo "==> Creation des milestones"

due_date() { # $1 = numero de semaine -> vendredi de cette semaine (ISO 8601)
  local offset=$(( ($1 - 1) * 7 + 4 ))
  date -u -d "$START_DATE +${offset} days" +%Y-%m-%dT23:59:59Z 2>/dev/null \
    || date -u -j -v+${offset}d -f "%Y-%m-%d" "$START_DATE" +%Y-%m-%dT23:59:59Z
}

EXISTING_MS=""
[ "$DRY_RUN" = "1" ] || EXISTING_MS=$(gh api "repos/${API_REPO}/milestones?state=all&per_page=100" --jq '.[].title' || true)

for w in 1 2 3 4; do
  title="Week $w"
  if echo "$EXISTING_MS" | grep -qx "$title"; then
    echo "   (existe deja) $title"; continue
  fi
  args=(-f "title=$title" -f "description=HydroZero - deadline of week $w")
  [ -n "$START_DATE" ] && args+=(-f "due_on=$(due_date "$w")")
  run gh api "repos/${API_REPO}/milestones" -X POST --silent "${args[@]}"
done

# ----------------------------------------------------------------------------
# 3. FONCTIONS UTILITAIRES
# ----------------------------------------------------------------------------
owner_name()  { case "$1" in M) echo Mohamed;; I) echo Israe;; A) echo Asmae;; W) echo Walid;; esac; }
owner_label() { case "$1" in M) echo owner:mohamed;; I) echo owner:israe;; A) echo owner:asmae;; W) echo owner:walid;; esac; }
owner_gh()    { case "$1" in M) echo "$GH_MOHAMED";; I) echo "$GH_ISRAE";; A) echo "$GH_ASMAE";; W) echo "$GH_WALID";; esac; }
phase_name()  { case "$1" in
  setup) echo "Setup & planning";; data) echo "Data preparation";; model) echo "Model development";;
  evaluation) echo "Evaluation & analysis";; website) echo "Website & documentation";; final) echo "Finalization";; esac; }

# task ID "Titre" START END PHASE "OWNERS" "Description" "item1" "item2" ...
task() {
  local id="$1" title="$2" start="$3" end="$4" phase="$5" owners="$6" desc="$7"
  shift 7
  local full_title="[T${id}] ${title}"
  local week_range="W${start}"; [ "$start" != "$end" ] && week_range="W${start}-W${end}"

  local labels="phase:${phase}" assignees="" owner_names="" o
  if [ "$owners" = "ALL" ]; then
    labels="${labels},owner:all-team"; owners="M I A W"; owner_names="All team"
  fi
  for o in $owners; do
    [ "$owner_names" = "All team" ] || owner_names="${owner_names:+$owner_names, }$(owner_name "$o")"
    [ "$owner_names" = "All team" ] || labels="${labels},$(owner_label "$o")"
    [ -n "$(owner_gh "$o")" ] && assignees="${assignees:+$assignees,}$(owner_gh "$o")"
  done

  local body
  body="**Phase:** $(phase_name "$phase")
**Schedule:** ${week_range} (deadline: end of week ${end})
**Owner(s):** ${owner_names}

### Description
${desc}

### Checklist"
  local item
  for item in "$@"; do body="${body}
- [ ] ${item}"; done
  body="${body}

---
_Task ${id}/24 - HydroZero project roadmap & team allocation_"

  if [ "$DRY_RUN" != "1" ]; then
    local found
    found=$(gh issue list $REPO_FLAG --state all --search "\"[T${id}]\" in:title" --json number --jq 'length' 2>/dev/null || echo 0)
    if [ "${found:-0}" != "0" ]; then echo "   (existe deja) ${full_title}"; return; fi
  fi

  echo "   + ${full_title}"
  local cmd=(gh issue create $REPO_FLAG --title "$full_title" --body "$body"
             --label "$labels" --milestone "Week ${end}")
  [ -n "$assignees" ] && cmd+=(--assignee "$assignees")
  run "${cmd[@]}"
}

# ----------------------------------------------------------------------------
# 4. LES 24 TACHES
# ----------------------------------------------------------------------------
echo "==> Creation des issues"

task 01 "Project setup, repo & planning" 1 1 setup ALL \
  "Set up the repository, branching rules, folder structure and the project planning baseline." \
  "Create repo structure (data/, src/, notebooks/, tests/, docs/)" \
  "Define branching & pull-request conventions" \
  "Set up environment (requirements / environment file)" \
  "Share and validate the 4-week roadmap"

task 02 "Dataset exploration (EDA)" 1 1 data "A" \
  "Explore the dataset: class distribution, image sizes, quality issues and label noise." \
  "Compute class and digit distributions" \
  "Inspect image sizes, aspect ratios and quality" \
  "Identify anomalies and mislabeled samples" \
  "Write EDA notebook and summary"

task 03 "Train/val split & label checks" 1 2 data "A M" \
  "Build a reproducible train/validation split and verify label consistency." \
  "Create a seeded, reproducible split" \
  "Check for leakage between train and validation" \
  "Run automatic label sanity checks" \
  "Document the split in the README"

task 04 "Difficulty tags (blur, glare, half-digit...)" 2 2 data "A W" \
  "Tag each sample with a difficulty category to enable error analysis by difficulty later." \
  "Define the tag taxonomy (blur, glare, half-digit, ...)" \
  "Tag train/val/test samples" \
  "Store tags in a versioned metadata file" \
  "Report tag distribution"

task 05 "Metrics & evaluation protocol" 1 2 evaluation "W" \
  "Define metrics and the evaluation protocol shared by all models so results are comparable." \
  "Choose metrics (accuracy, CER, per-digit, rejection rate, ...)" \
  "Implement the shared evaluation module" \
  "Define the rules for using the official test set" \
  "Document the protocol"

task 06 "Preprocessing & augmentation study" 2 3 data "A W" \
  "Study preprocessing and augmentation strategies and measure their impact." \
  "Implement preprocessing pipeline" \
  "Implement augmentations (blur, brightness, rotation, ...)" \
  "Run ablation experiments" \
  "Summarize findings for the report"

task 07 "HOG-SVM baseline - Asmae" 1 2 model "A" \
  "Implement, train, evaluate and be able to explain the classical HOG + SVM baseline." \
  "Implement HOG feature extraction" \
  "Train and tune the SVM" \
  "Evaluate with the shared protocol" \
  "Prepare explanation for the model walkthrough"

task 08 "CNN multi-head (ResNet18) - Israe" 2 3 model "I" \
  "Implement, train, evaluate and be able to explain the multi-head CNN based on ResNet18." \
  "Implement ResNet18 backbone with multi-head output" \
  "Train and tune hyperparameters" \
  "Evaluate with the shared protocol" \
  "Prepare explanation for the model walkthrough"

task 09 "CRNN + CTC - Mohamed" 2 3 model "M" \
  "Implement, train, evaluate and be able to explain the CRNN model with CTC loss." \
  "Implement CNN + RNN + CTC architecture" \
  "Implement CTC decoding" \
  "Train, tune and evaluate with the shared protocol" \
  "Prepare explanation for the model walkthrough"

task 10 "ViT multi-head - Walid" 2 3 model "W" \
  "Implement, train, evaluate and be able to explain the multi-head Vision Transformer." \
  "Implement ViT with multi-head output" \
  "Train and tune hyperparameters" \
  "Evaluate with the shared protocol" \
  "Prepare explanation for the model walkthrough"

task 11 "Inference pipeline & API" 3 3 model "M I" \
  "Build the inference pipeline and the API that will serve the models to the website." \
  "Implement a unified predict() interface for all models" \
  "Expose the pipeline through an API endpoint" \
  "Handle errors and invalid inputs" \
  "Document the API contract"

task 12 "Website UX/UI design" 1 2 website "I" \
  "Design the user experience and interface of the HydroZero website." \
  "Define user flows" \
  "Produce wireframes / mockups" \
  "Validate the design with the team"

task 13 "Website front-end build" 2 3 website "I A" \
  "Implement the front-end according to the approved design." \
  "Build the main pages and components" \
  "Make the interface responsive" \
  "Connect to a mock API until the real one is ready"

task 14 "Website integration & validation log" 4 4 website "I M" \
  "Integrate the website with the inference API and keep a validation log of what was tested." \
  "Connect front-end to the inference API" \
  "Test end-to-end scenarios" \
  "Fill in the validation log" \
  "Fix integration bugs"

task 15 "Calibration & rejection threshold" 3 3 evaluation "W M" \
  "Calibrate model confidence and choose a rejection threshold for uncertain predictions." \
  "Measure calibration (reliability diagram, ECE)" \
  "Apply calibration (e.g. temperature scaling)" \
  "Select the rejection threshold" \
  "Integrate the threshold into the inference pipeline"

task 16 "Error analysis by difficulty" 3 4 evaluation "A W" \
  "Analyze model errors per difficulty tag to understand strengths and weaknesses." \
  "Compute metrics per difficulty tag" \
  "Review representative failure cases" \
  "Compare models across difficulties" \
  "Write the analysis for the report"

task 17 "Model walkthrough: everyone explains theirs" 4 4 evaluation ALL \
  "Each member presents and explains their own model so the whole team can defend every approach." \
  "Prepare a short explanation per model" \
  "Hold the walkthrough session" \
  "Collect and answer questions"

task 18 "Final evaluation on official test set" 4 4 evaluation "W" \
  "Run the final evaluation of all models on the official test set, once, following the protocol." \
  "Freeze models and configurations" \
  "Run the evaluation with the shared protocol" \
  "Produce final result tables and figures"

task 19 "CPU latency & memory benchmark" 4 4 evaluation "M" \
  "Benchmark inference latency and memory usage of each model on CPU." \
  "Define benchmark protocol (warm-up, batch size, repetitions)" \
  "Measure latency and memory for each model" \
  "Report results"

task 20 "Unit tests & reproducibility" 2 4 final "A" \
  "Write unit tests and make sure all experiments can be reproduced." \
  "Write unit tests for data, preprocessing and metrics" \
  "Fix seeds and document the environment" \
  "Provide scripts to reproduce the main results" \
  "Run the full test suite before submission"

task 21 "README & documentation" 3 4 website "I" \
  "Write the README and project documentation." \
  "Project overview and installation" \
  "Usage (training, evaluation, inference, website)" \
  "Results summary and repository structure"

task 22 "Report writing (~30 pages)" 3 4 final ALL \
  "Write the final project report (~30 pages) covering data, models, evaluation and analysis." \
  "Agree on the outline and split sections" \
  "Write first draft of each section" \
  "Cross-review and harmonize" \
  "Final proofreading and formatting"

task 23 "Slides & demo script" 4 4 website "I" \
  "Prepare the presentation slides and the live demo script." \
  "Build the slide deck" \
  "Write the demo script" \
  "Prepare a backup in case the live demo fails"

task 24 "Final testing, rehearsal & submission" 4 4 final ALL \
  "Final checks, a full rehearsal of the presentation and the submission of all deliverables." \
  "Run final tests on a clean environment" \
  "Rehearse the presentation and demo" \
  "Submit report, code, slides and any required files"

echo "==> Termine. 24 taches traitees."