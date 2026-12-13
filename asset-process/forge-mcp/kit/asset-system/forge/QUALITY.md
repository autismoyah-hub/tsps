# Does a critic find the actual defect?

Keep a private answer key with an independent evaluator. Use a family name for the entire lineage including variants and both revisions. Declare all families used in development. Reserve separate subjects and record the SHA-256 of the exact key bytes before grading. The registered case IDs define the denominator.

```json
{"domain_id":"object_furniture","development_families":["cart"],"cases":[
  {"id":"k1","family":"lockbox","kind":"lost relief","fault":"b","location":"lid"},
  {"id":"k2","family":"bench","kind":"benign","fault":"neither"}
]}
```

Give the critic anonymous images in separate contexts. Show A on the left in the first read and B on the left in the second. Use fresh display identifiers. Ask for the defective side and a location from a public region or beat vocabulary. Allow `neither` and `unsure`. Never reveal the key to the reader. Collect the answers before the evaluator associates them with cases.

```json
{"key_sha256":"<prior digest>","reads":[
  {"id":"k1","ab":{"fault":"right","location":"lid"},"ba":{"fault":"left","location":"lid"}},
  {"id":"k2","ab":{"fault":"neither"},"ba":{"fault":"neither"}}
]}
```

Call `evaluate_quality_experiment` with `key_file`, `key_sha256` and `reads_file`. The first argument and last argument are local JSON file paths. The read log is evaluated against a frozen key. The tool cannot prove when it was registered, whether observers were blind, whether labels are true or whether near duplicates have different family names.

Missing or uncertain answers reduce coverage and agreement. Both orientations must identify the same physical fault and location. Either unnecessary edit counts against a benign control. Review coverage beside false edits, since abstaining everywhere avoids false edits. The interval resamples entire defect families and is unreliable on small sets. Inspect individual issues and negative controls. Use a fresh holdout after tuning.

This evaluates fault detection. To test advice, compare repairs against unaided and previous-method controls under fixed conditions and check the hidden view. To test artistic preference, run a separate, balanced comparison against real peers as described in [AUTHORSHIP.md](AUTHORSHIP.md).

## Does the picture say what you intended?

Use `prepare_first_look` before showing comparisons or disclosing a brief. This tests a single native-size still, including a frame from motion. Watch the full action separately. Decide what recognition and a visible detail each mean before collecting answers.

Give the custodian a private plan like this. Add cases for revisions, unrelated subjects and checks. Keep every related variant, camera and fit in one family. Match camera, scale, light and action across the cases being compared. Register exact original pixel dimensions and file hashes from the game capture. Use opaque RGB or RGBA PNG files without captions, visible identifiers or colour profiles requiring conversion.

```json
{"readers":2,"cases":[
  {"id":"a","family":"passage","domain_id":"object_furniture","condition":"entry","file":"one.png","sha256":"<digest>","identity":"a toll booth","detail":"raised arm"},
  {"id":"b","family":"passage","domain_id":"object_furniture","condition":"entry","file":"two.png","sha256":"<digest>","identity":"a toll booth","detail":"raised arm"}
]}
```

1. Call `prepare_first_look` with `plan_file` and an unused `out_dir`. Preserve the returned key digest outside the run. Each reader sees one anonymous image from each family. Assignments differ by at most one reader per variant. For more observations increase the number of separate readers. Never show anyone a second version of the same subject in this test.
2. Give each new reader access only to one room. Have them use READ.txt and return a JSON array outside it. Freeze their exact response files before disclosing the brief. Preserve those files, combine the arrays without changing any observations and record the pooled file's SHA-256.
3. Have a separate reviewer check the originals, pictures and words. Record codes against the registered definitions. Use `clear`, `guess`, `different` or `unknown` for identity. Use `clear`, `different` or `unknown` for the detail. Silence is unknown. Quote the exact words for any other code. Compute `text_sha256` on the decoded text in UTF-8.
4. Call `audit_first_look` with `key_file`, `key_sha256`, `reads_file`, `reads_sha256` and `codes_file`. Keep the rooms unchanged. Investigate cases where readers saw the detail but named another subject. Try a single change to the relationship between shapes. Test the opposing view and any regression with fresh observers.

Example response and corresponding independent coding file follow.

```json
[{"id":"<opaque filename stem>","sha256":"<room image digest>","text":"A train crossing with the arm up."}]
```

```json
{"key_sha256":"<lock>","reads_sha256":"<pooled digest>","codes":[
  {"id":"<opaque filename stem>","text_sha256":"<digest>","identity":"different","identity_quote":"train crossing","detail":"clear","detail_quote":"arm up"}
]}
```

These checks bind the quoted text and images. They cannot verify who read them, historical exposure, when records were frozen, fairness of framing or the truth of a code. Keep missing answers, guesses and uncoded reads separate. Do not combine different tasks into a preference score or use repeated views as independent commissions.
