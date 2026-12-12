# Guided learning notes

Follow one part at a time. Before moving on, explain what each artifact is for in your own words and compare your own run's output with the relevant report.

## A — Data

Generate fixed-seed fake orders and tickets. Audit missing values and duplicates first; then clean into new files so the original input remains auditable. Features summarize delivery delay and customer/order context for later models.

## B — Refund risk

Segments describe customer profiles; classifiers estimate a probability from historical labels. A score is a ranking signal, while a threshold turns it into an operational action. The false-negative penalty is much larger than the false-positive check cost, so threshold choice matters. Examine cross-validation and city-tier gaps before proposing use.

## C — Ticket language

Text cleanup removes tracking noise. TF–IDF gives more weight to informative words. A sentence embedding captures semantic similarity, and a small neural network learns the mapping from embedding to queue. Read misclassified tickets to understand where distractors cause errors.

## D — Policy answers

Chunking decides what evidence can be retrieved. Retrieval provides the source text; the mock responder keeps this offline and predictable. A similarity threshold controls refusal, so test both genuine policy questions and unrelated questions.

## E — Agent

Tools perform narrow, inspectable operations. The agent decides when to call them; memory keeps key facts and similar old turns. A trace makes each decision reviewable. Reject malformed references before any data lookup.

## F — API

FastAPI validates input shapes and calls the same functions used by scripts. Keep it on localhost. Measure single and batch prediction separately, then document model scope, oversight and drift triggers.
