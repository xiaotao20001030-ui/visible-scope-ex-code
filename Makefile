.PHONY: verify verify-fast verify-checksums tables manifest compile

verify:
	python3 scripts/verify_artifact.py

verify-fast:
	python3 scripts/verify_artifact.py --fast

verify-checksums:
	python3 scripts/verify_artifact.py --checksums

tables:
	python3 scripts/rebuild_key_results.py

manifest:
	python3 scripts/build_manifest.py

compile:
	python3 -m compileall -q scripts experiments/01_BIRD_Core_Dose_GRAST experiments/02_Hard_Distractor experiments/03_Missing_Column_Audit experiments/04_E3_Unified_Rerun experiments/05_Multiseed_and_Llama_Replication

