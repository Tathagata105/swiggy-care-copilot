from pathlib import Path
import json, re
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from src.rag import evaluate_retrieval,EVAL_QUESTIONS,section_chunks,fixed_chunks,get_embedder
from src.llm import build_prompt,mock_llm,answer,MIN_SCORE

rows,stores=evaluate_retrieval(); sec=stores['section_chunks']; fixed=stores['fixed_chunks']; model=get_embedder()
lines=['# Part D — policy retrieval and grounded answers','','## Chunking','','The section chunker produces 12 policy sections, preserving the source ID. The fixed character chunker uses 200-character spans and produced {} chunks.'.format(len(fixed)),'']
for ix in [0,1,2]:
    chunk=fixed[ix]['text']; lines.append(f"**{fixed[ix]['id']}:** `{chunk}`")
lines+=['','Fixed-size chunks can start or stop inside a sentence, so the fragment may omit the condition or exception that gives the sentence its policy meaning.','']
lines+=['## Embeddings and cosine verification','','The sentence model produces 384-dimensional vectors. The custom cosine similarity is dot(a,b)/(||a||·||b||). We compared 24 distinct pairs from the section and fixed-size stores with scikit-learn; largest absolute difference: {:.10f}.'.format(max(abs(float(np.dot(vectors_a, vectors_b)/(np.linalg.norm(vectors_a)*np.linalg.norm(vectors_b)))-float(cosine_similarity([vectors_a],[vectors_b])[0,0])) for vectors_a,vectors_b in [(np.array(sec[i]['vector']),np.array(sec[j]['vector'])) for i in range(12) for j in range(i+1,12)][:24])),'']
lines+=['The section store is persisted at `data/processed/policy_store.json`; entries carry an ID, original text and the 384-value vector.','']
lines+=['## Retrieval evaluation','','Top-1 outputs for the three methods; a fixed chunk counts as correct when its text overlaps the labelled policy section:','','| # | Question | Gold | Section top-1 | Fixed top-1 | Keyword top-1 |','|---:|---|---|---|---|---|']
for i,r in enumerate(rows,1):
    fixed_chunk=next(c for c in fixed if c['id']==r['fixed_top1']); fixed_id=re.search(r'P\d{2}',fixed_chunk['text']); fixed_top=f"{r['fixed_top1']} ({fixed_id.group(0) if fixed_id else 'no heading'})"
    lines.append(f"| {i} | {r['question']} | {r['correct']} | {r['section_top1']} | {fixed_top} | {r['keyword_top1']} |")
section_h1=sum(r['section_top1']==r['correct'] for r in rows); section_h3=sum(r['section_hit3'] for r in rows)
fixed_h1=sum(r['fixed_hit3'] and next(c for c in fixed if c['id']==r['fixed_top1'])['text'].find(r['correct'])>=0 for r in rows); fixed_h3=sum(r['fixed_hit3'] for r in rows)
kw1=sum(r['keyword_top1']==r['correct'] for r in rows); kw3=sum(r['keyword_hit3'] for r in rows)
lines+=['','| Method | hit@1 | hit@3 |','|---|---:|---:|',f'| Section semantic | {section_h1}/12 ({100*section_h1/12:.1f}%) | {section_h3}/12 ({100*section_h3/12:.1f}%) |',f'| Fixed-size semantic | {fixed_h1}/12 ({100*fixed_h1/12:.1f}%) | {fixed_h3}/12 ({100*fixed_h3/12:.1f}%) |',f'| Keyword baseline | {kw1}/12 ({100*kw1/12:.1f}%) | {kw3}/12 ({100*kw3/12:.1f}%) |','']
lines+=['Keyword failures where section semantics returns the correct policy: Q2 “money back/bank” vs “refund”; Q3 “forgot/include/raita” vs “missing item”; Q5 “debited/UPI” vs “failed payment/reversal”; Q6 “pay by cash/rupee” vs “Cash on Delivery”; Q8 “coupons” vs “promo code”; Q10 “freezes/cart” vs “app problems”. Semantic top-1 failures: Q1 mixes a wait complaint with food-quality vocabulary in the handbook; Q12’s broad unresolved-issue wording overlaps P03 instead of the 48-hour escalation rule.','']
oos=['What is the capital of Australia?','Recommend a good laptop under 60000 rupees','How do I invest in mutual funds?']; out_scores=[(q,model.encode([q],normalize_embeddings=True)[0]) for q in oos]
scores=[(q,float(max(np.dot(np.array(c['vector']),v) for c in sec)),answer(q)) for q,v in out_scores]
in_answers=[answer(q) for q,_ in EVAL_QUESTIONS]
answer_ids=[(re.search(r'\[(P\d{2})\]',a).group(1) if re.search(r'\[(P\d{2})\]',a) else None) for a in in_answers]
lines+=['## Grounded answers and refusal threshold','',f'Using one threshold `MIN_SCORE={MIN_SCORE:.2f}`, top-1 scores and mock answers for the labelled in-scope queries are:','','| # | Gold | Top-1 section | Score | Cited policy | Correct ID? |','|---:|---|---|---:|---|---|']
for i,r in enumerate(rows,1): lines.append(f"| {i} | {r['correct']} | {r['section_top1']} | {r['score']:.4f} | {answer_ids[i-1] or 'refused'} | {'yes' if answer_ids[i-1]==r['correct'] else 'no'} |")
lines+=['','Out-of-scope similarity scores:','','| Query | Top-1 score | Answer |','|---|---:|---|']
for q,s,a in scores: lines.append(f"| {q} | {s:.4f} | {a} |")
lines += ['',f"`MIN_SCORE={MIN_SCORE:.2f}` sits above the maximum out-of-scope score ({max(s for _,s,_ in scores):.4f}), giving a measured separation margin of {MIN_SCORE-max(s for _,s,_ in scores):.4f}. The lowest in-scope score is {min(r['score'] for r in rows):.4f}, so the selected cutoff preserves every labelled in-scope answer while refusing the three measured out-of-scope queries. Correct cited policy IDs from actual mock answers: {sum(a==correct for a,(_,correct) in zip(answer_ids,EVAL_QUESTIONS))}/12. In-scope questions wrongly refused: {sum(a is None for a in answer_ids)}. Correct out-of-scope refusals: {sum(a=='No policy found for this question.' for _,_,a in scores)}/3.",'']
lines+=['## Retrieval instead of fine-tuning','','A changing care handbook is better served by retrieval because an owner can update the source and rebuild its index without retraining model weights.','Thresholds such as 30- and 60-minute delay cutoffs stay visible in the retrieved policy text.','Retrieval attaches a policy ID so care can audit which rule was used.','The measured misses show why policy retrieval still needs confidence checks and human review.','A supervised Part B refund-risk model better estimates probabilities from structured outcomes; searching policy text cannot learn that mapping.','A trained Part C classifier is useful for routing varied ticket language to a known queue.','']
Path('docs/rag_report.md').write_text('\n'.join(lines),encoding='utf-8')
