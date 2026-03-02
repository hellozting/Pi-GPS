#!/usr/bin/env python3
"""
Prepare Pi-GPS test data for Kaggle upload.

Combines:
  - Geometry3K test data (from data/geometry3k/test/) → problem text, choices, ground truth
  - Parser/diagram_parser/PGDP.json                   → diagram logic forms
  - Disambiguation_module/disambiguated_text_logic_forms_pred.json → text logic forms
  - Theorem_predictor/LLM_pred_seq.json               → theorem sequences

Output: data/pigps_test.csv (upload this to Kaggle as a dataset)

Usage:
    # 1. Download Geometry3K: https://lupantech.github.io/inter-gps/#Dataset
    #    Extract to: data/geometry3k/
    python prepare_kaggle_data.py

    # 2. Upload to Kaggle (after running):
    #    kaggle datasets create -p data/
    #    or manually via https://www.kaggle.com/datasets
"""

import os
import json
import csv
import argparse


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description='Prepare Pi-GPS data for Kaggle')
    parser.add_argument('--geometry3k_path', default='data/geometry3k',
                        help='Path to Geometry3K dataset root (default: data/geometry3k)')
    parser.add_argument('--output', default='data/pigps_test.csv',
                        help='Output CSV file (default: data/pigps_test.csv)')
    parser.add_argument('--start_id', type=int, default=2401,
                        help='First test problem ID inclusive (default: 2401)')
    parser.add_argument('--end_id', type=int, default=3001,
                        help='Last test problem ID inclusive (default: 3001)')
    args = parser.parse_args()

    # ── Load Pi-GPS parsed data ──────────────────────────────────────────────
    print("Loading Pi-GPS parsed data...")
    diagram_data  = load_json('Parser/diagram_parser/PGDP.json')
    text_data     = load_json('Disambiguation_module/disambiguated_text_logic_forms_pred.json')
    theorem_data  = load_json('Theorem_predictor/LLM_pred_seq.json')
    print(f"  Diagram logic forms  : {len(diagram_data):>5} problems")
    print(f"  Text logic forms     : {len(text_data):>5} problems")
    print(f"  Theorem sequences    : {len(theorem_data):>5} problems")

    # ── Check Geometry3K availability ────────────────────────────────────────
    test_path = os.path.join(args.geometry3k_path, 'test')
    if not os.path.exists(test_path):
        print(f"\nERROR: Geometry3K test data not found at '{test_path}'")
        print("Download the dataset from: https://lupantech.github.io/inter-gps/#Dataset")
        print("Extract so that this path exists: data/geometry3k/test/2401/data.json")
        return

    # ── Process each test problem ─────────────────────────────────────────────
    rows = []
    missing = []

    for pid in range(args.start_id, args.end_id + 1):
        pid_str = str(pid)

        data_json_path = os.path.join(test_path, pid_str, 'data.json')
        if not os.path.exists(data_json_path):
            missing.append(pid)
            continue

        raw = load_json(data_json_path)

        # Ground truth fields
        problem_text  = raw.get('problem_text', raw.get('problem', ''))
        choices       = raw.get('choices', [])          # ["A: 12", "B: 16", "C: 14", "D: 10"]
        precise_vals  = raw.get('precise_value', [])    # [12.0, 16.0, 14.0, 10.0]
        answer_letter = raw.get('answer', '')            # "A"

        # Pi-GPS parsed outputs
        diag    = diagram_data.get(pid_str, {})
        text    = text_data.get(pid_str, {})
        theorem = theorem_data.get(pid_str, {})

        diagram_logic_forms = diag.get('diagram_logic_forms', [])
        text_logic_forms    = text.get('text_logic_forms', [])
        theorem_seqs        = theorem.get('num_seqs', [])

        # Numerical ground-truth value (for "closest choice" evaluation)
        gt_idx       = ord(answer_letter) - 65 if answer_letter else -1
        answer_value = precise_vals[gt_idx] if 0 <= gt_idx < len(precise_vals) else None

        rows.append({
            'id'                  : pid,
            'problem_text'        : problem_text,
            'choices'             : json.dumps(choices),
            'precise_values'      : json.dumps(precise_vals),
            'answer_letter'       : answer_letter,
            'answer_value'        : answer_value,
            'diagram_logic_forms' : json.dumps(diagram_logic_forms),
            'text_logic_forms'    : json.dumps(text_logic_forms),
            'theorem_sequence'    : json.dumps(theorem_seqs),
        })

    if missing:
        print(f"\nWarning: {len(missing)} problems not found in Geometry3K test data")
        if len(missing) <= 10:
            print("  Missing IDs:", missing)

    # ── Write CSV ─────────────────────────────────────────────────────────────
    os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)
    fieldnames = [
        'id', 'problem_text', 'choices', 'precise_values',
        'answer_letter', 'answer_value',
        'diagram_logic_forms', 'text_logic_forms', 'theorem_sequence',
    ]
    with open(args.output, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved {len(rows)} problems → {args.output}")
    print("\nNext steps:")
    print("  1. Create a Kaggle dataset using the metadata in data/dataset-metadata.json")
    print("  2. kaggle datasets create -p data/")
    print("  3. (Or upload manually at https://www.kaggle.com/datasets/new)")
    print("  4. Reference the dataset in pigps_llm_verify.ipynb")


if __name__ == '__main__':
    main()
