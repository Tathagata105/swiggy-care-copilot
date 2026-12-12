# Part D — policy retrieval and grounded answers

## Chunking

The section chunker produces 12 policy sections, preserving the source ID. The fixed character chunker uses 200-character spans and produced 15 chunks.

**fixed-000:** `# Care Policy Handbook

## P01 - Late Delivery Compensation
When an order arrives 30 minutes or more after the promised ETA, the customer receives a 50 INR wallet credit. When it arrives 60 minutes or`
**fixed-001:** ` more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request.

## P02 - Refund Timelines
Approved refunds go back to the original paym`
**fixed-002:** `ent method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was pl`

Fixed-size chunks can start or stop inside a sentence, so the fragment may omit the condition or exception that gives the sentence its policy meaning.

## Embeddings and cosine verification

The sentence model produces 384-dimensional vectors. The custom cosine similarity is dot(a,b)/(||a||·||b||). We compared 24 distinct pairs from the section and fixed-size stores with scikit-learn; largest absolute difference: 0.0000000000.

The section store is persisted at `data/processed/policy_store.json`; entries carry an ID, original text and the 384-value vector.

## Retrieval evaluation

Top-1 outputs for the three methods; a fixed chunk counts as correct when its text overlaps the labelled policy section:

| # | Question | Gold | Section top-1 | Fixed top-1 | Keyword top-1 |
|---:|---|---|---|---|---|
| 1 | My food reached after an hour, do I get anything for the wait? | P01 | P04 | fixed-004 (P04) | P04 |
| 2 | How long until the money is back in my bank account after cancelling? | P02 | P02 | fixed-002 (no heading) | P05 |
| 3 | They forgot to include my raita | P03 | P03 | fixed-003 (P03) | P01 |
| 4 | The biryani was stone cold and soggy when it arrived | P04 | P04 | fixed-004 (P04) | P04 |
| 5 | Amount debited from my UPI but the order did not go through | P05 | P05 | fixed-005 (P05) | P02 |
| 6 | Can I pay by cash for a 3000 rupee order? | P06 | P06 | fixed-007 (P07) | P02 |
| 7 | I changed my mind right after placing the order, any charge? | P07 | P07 | fixed-008 (no heading) | P07 |
| 8 | Can I use two coupons together? | P08 | P08 | fixed-009 (P08) | P06 |
| 9 | I got a new SIM and need to update my registered number | P09 | P09 | fixed-010 (P09) | P09 |
| 10 | The app freezes whenever I open the cart | P10 | P10 | fixed-012 (P11) | P02 |
| 11 | Do Gold members pay delivery fee on small orders? | P11 | P11 | fixed-007 (P07) | P11 |
| 12 | Nobody solved my issue for three days, who do I talk to? | P12 | P03 | fixed-014 (no heading) | P02 |

| Method | hit@1 | hit@3 |
|---|---:|---:|
| Section semantic | 10/12 (83.3%) | 11/12 (91.7%) |
| Fixed-size semantic | 5/12 (41.7%) | 7/12 (58.3%) |
| Keyword baseline | 4/12 (33.3%) | 9/12 (75.0%) |

Keyword failures where section semantics returns the correct policy: Q2 “money back/bank” vs “refund”; Q3 “forgot/include/raita” vs “missing item”; Q5 “debited/UPI” vs “failed payment/reversal”; Q6 “pay by cash/rupee” vs “Cash on Delivery”; Q8 “coupons” vs “promo code”; Q10 “freezes/cart” vs “app problems”. Semantic top-1 failures: Q1 mixes a wait complaint with food-quality vocabulary in the handbook; Q12’s broad unresolved-issue wording overlaps P03 instead of the 48-hour escalation rule.

## Grounded answers and refusal threshold

Using one threshold `MIN_SCORE=0.20`, top-1 scores and mock answers for the labelled in-scope queries are:

| # | Gold | Top-1 section | Score | Cited policy | Correct ID? |
|---:|---|---|---:|---|---|
| 1 | P01 | P04 | 0.4460 | P04 | no |
| 2 | P02 | P02 | 0.5340 | P02 | yes |
| 3 | P03 | P03 | 0.3080 | P03 | yes |
| 4 | P04 | P04 | 0.2763 | P04 | yes |
| 5 | P05 | P05 | 0.5190 | P05 | yes |
| 6 | P06 | P06 | 0.5507 | P06 | yes |
| 7 | P07 | P07 | 0.4088 | P07 | yes |
| 8 | P08 | P08 | 0.4246 | P08 | yes |
| 9 | P09 | P09 | 0.4905 | P09 | yes |
| 10 | P10 | P10 | 0.5306 | P10 | yes |
| 11 | P11 | P11 | 0.6623 | P11 | yes |
| 12 | P12 | P03 | 0.3322 | P03 | no |

Out-of-scope similarity scores:

| Query | Top-1 score | Answer |
|---|---:|---|
| What is the capital of Australia? | 0.0207 | No policy found for this question. |
| Recommend a good laptop under 60000 rupees | 0.1381 | No policy found for this question. |
| How do I invest in mutual funds? | 0.0462 | No policy found for this question. |

`MIN_SCORE=0.20` sits above the maximum out-of-scope score (0.1381), giving a measured separation margin of 0.0619. The lowest in-scope score is 0.2763, so the selected cutoff preserves every labelled in-scope answer while refusing the three measured out-of-scope queries. Correct cited policy IDs from actual mock answers: 10/12. In-scope questions wrongly refused: 0. Correct out-of-scope refusals: 3/3.

## Retrieval instead of fine-tuning

A changing care handbook is better served by retrieval because an owner can update the source and rebuild its index without retraining model weights.
Thresholds such as 30- and 60-minute delay cutoffs stay visible in the retrieved policy text.
Retrieval attaches a policy ID so care can audit which rule was used.
The measured misses show why policy retrieval still needs confidence checks and human review.
A supervised Part B refund-risk model better estimates probabilities from structured outcomes; searching policy text cannot learn that mapping.
A trained Part C classifier is useful for routing varied ticket language to a known queue.
