# What the experiments establish

[Sheet-only instructions](sheet-only.md) · [Choose another route](methods.md) · [Record the next comparison](review.md)

## The three preferred standing studies

The design step was **selection from a library of already finished characters**. The source artist had resolved the pose, proportions, far side and paint before the exercise began. One posed body supplied all six views. The exercise tested how another maker could translate that evidence into a new, low-face-count body. It left concept generation, rigging and gameplay as separate questions.

1. The research search removed names already present in the target game, repeated component combinations, subjects smaller than two tiles and assemblies of more than three models. A rough 2,500–9,000 triangle screen reduced the pool. These were convenient search filters. Applying them as a design specification could exclude an excellent fit.
2. The selector compared 28 subjects at 35° and 90° and chose three by eye. Subject position and texture placement survived rotation. Each selected pose was frozen before the maker saw it.
3. Two independent makers per subject worked from the same level and elevated pictures. One brief left the interpretation of the details to the maker. The other added an explicit simplification recipe. The preferred bodies were the **left column**, made from the pictures with the first brief. The default handoff here preserves that choice. The optional `--full` adds measurement aids only.
4. The bodies were compared as standing figures. One maker might capture a hooked profile and another the asymmetry of the face. A technically close outline can still miss both. A second reading tests the individual interpretation as well as the method.

The public exercise substitutes original GLBs or original local HSL bodies for the private research material. [The example](example/notes.md) demonstrates the drawing, handoff and inspection steps. Its answer is supplied for practice. It cannot establish that an independently commissioned design or a given maker will perform as well as the original three. The proposed checks before rigging and during play go beyond the historical standing test.

## Two boards with different jobs

| Board | Input | Decision |
| --- | --- | --- |
| `sheet candidates` | Finished original designs, two angles each | Which subject has a resolved pose, face, paint and rear view worth drawing? |
| `sheet refs` | Locally available NPCs, one fitted angle each | Which existing examples should a reviewer study more closely? |

The reference grid was made **after** the first judging round. It did not generate the concepts. A later comparison with familiar examples above each pair recovered only four of twelve known controls. That round was stopped. Showing an impressive grid does little to establish that reviewers can reliably detect the intended difference.

To repeat the sampling procedure where local historical indexes are available, keep the following information private.

1. Traverse revision 239 NPC definitions in their recorded order, keeping one eligible occurrence per single body model. Require inclusion in the dated corpus, first observed at sample 6 or later (May 2019 in that corpus), and strictly more than 700 and fewer than 2,600 source faces. First observation tells us when a sample contained the model. It may have appeared earlier.
2. Use the historical face neighbourhood and earlier-version screens where available. The original study required less than 10% known faces, excluded older high-detail matches and applied [the lineup exclusions](../kit/osrskit/lineup.py) for familiar subjects. These screens can miss reuse. They cannot prove authorship.
3. Preserve the eligible order, shuffle a copy with `random.Random("row").shuffle(ids)` in Python, and take the first 72. Without the same dated corpus and filters, choose local examples doing the same job and call it a fresh sample. Keep the ordered list with the review.
4. Pass those numbers to [the local reference command](sheet-only.md#keep-comparison-references-separate). It accepts one to 72 entries and does no historical filtering. Match cache revision, fonts, interpreter and packages before expecting exact pixels.

The [renderer](study/brief.py) turns each definition 35° at zero tilt, centres and fits it separately inside 198 × 200, expands HSL to RGB, applies lighting in floating point and downsamples at the end. Each tile labels the number, short name and face count. With nine columns and eight rows the whole grid is 1,809 × 1,784. A local replay matched every pixel with the original inputs and font. The grid deliberately loses relative scale. Always restore scale in the client.

## What to borrow from other trials

These are observations from design trials with **AI reviewers**. Counts refer to decisions in those particular comparisons. Questions, panels and units differ. They are neither a probability of success for a new design nor an owner's verdict.

| Study | Recorded observation | Useful next test |
| --- | --- | --- |
| Four starts, six designs each | Picture-first work took 17 of 24 preference choices. Movement took four, world two and small silhouettes one. Perceived authenticity varied across panels. | Ask separately what someone wants to see and what looks at home in the game. Include the writing and selection step when testing the picture route. |
| Family resemblance | Reviewers recognised the setting in eight of eight cases. The group did little for individual authenticity. | Test one member away from its family. |
| Three creatures, 26 constructions | Neither extra paintings nor a measured sculpt showed a consistent advantage over one good painting. Differences between two makers could be larger. | Compare two independent readings of identical inputs. Inspect difficult depths and hidden limbs. |
| Holdfast, ten subjects | Hand construction from a painting won 98 of 115 comparisons against automatic reductions. Even attractive results could be too pale or complex in context. | Check the object next to its neighbours, in operation and at normal scale. |
| [Layout](../craft/laying.md) | Written layout guidance beat a whole-place painting in 91 of 96 choices. In the next unfamiliar-place test real scenes were picked 17 of 32 times. Dense streets were distinguishable in 60 of 64. | Keep streets separate. Include surrounding buildings, traffic, doors and reverse views. |
| [Strike revision](../craft/motion.md) | Whole-body revisions took 24 of 24 initial choices. Later, ten of fourteen actions kept a revision. Four kept the original. | Check load, contact and recovery at the same event cycle. Keep an unchanged control. |

In a full checkout the December 26 three-creature and Holdfast notes are under `asset-process/trials/2026-12-26-three-creatures/` and `asset-process/trials/2026-12-26-holdfast/`. Those folders and the private source collections are unnecessary for the quickstart. The [standard blind review guide](../craft/blind.md) gives additional controls.

A repeatable procedure can reproduce its inputs, saved output and review conditions. It cannot guarantee character, authenticity or a good encounter. Record a weakness in concrete terms and leave the final judgement with the owner.
