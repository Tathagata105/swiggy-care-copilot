# Part C — ticket text classification

## Cleaning examples

| Original | Cleaned and stemmed |
|---|---|
| I was promised a refund but nothing has come back to my account, very disappointed!!! | promis refund come account disappoint |
| GOT PANEER INSTEAD OF CHICKEN, WRONG ITEM DELIVERED, THIS IS URGENT | got paneer instead chicken wrong item deliv urgent |
| CARD WAS CHARGED AND THE APP SAYS PAYMENT PENDING, THIS IS URGENT | card charg app say payment pend urgent |
| incomplete order delivered, the raita is absent https://help.example.com/t/6474 | incomplet order deliv raita absent |
| order delayed by almost an hour, nobody is updating me, thanks | order delay hour updat thank |

Porter stemming keeps short routing features: `waiting→wait`, `updating→updat`, and `undercooked→undercook`. An untagged WordNet lemmatizer generally leaves these inflected forms unchanged; stemming helps group surface forms in short messages but can make some outputs less readable.

## Sparse text matrices

Vocabulary size: **170**. Bag-of-Words shape `(900, 170)`, zero cells `96.125%`. TF-IDF shape `(900, 170)`, zero cells `96.125%`.

## Manual TF–IDF worked example

Ticket index 2, term `card`: TF = count/length = 1/7 = 0.142857; document frequency = 26/900; IDF = ln(900/26) = 3.544298; TF–IDF = 0.142857 × 3.544298 = 0.506328. Top five terms by the manual unnormalised `tfidf_manual` score: `[('card', 0.5063283179004041), ('pend', 0.5063283179004041), ('say', 0.5063283179004041), ('charg', 0.42482190954788795), ('app', 0.34938370523353124)]`.

## Ticket class balance

| category | tickets |
| --- | --- |
| refund_status | 150 |
| wrong_or_missing_item | 150 |
| payment_failure | 150 |
| late_delivery | 150 |
| app_or_account | 150 |
| food_quality | 150 |

## TF-IDF logistic regression

Macro-F1: **0.9500**.

| category | precision | recall | f1-score |
| --- | --- | --- | --- |
| app_or_account | 0.9032 | 0.9333 | 0.918 |
| food_quality | 1.0 | 0.9333 | 0.9655 |
| late_delivery | 0.9355 | 0.9667 | 0.9508 |
| payment_failure | 0.9375 | 1.0 | 0.9677 |
| refund_status | 1.0 | 0.9 | 0.9474 |
| wrong_or_missing_item | 0.9355 | 0.9667 | 0.9508 |

Confusion matrix, rows and columns ordered by class name:

| true / predicted | app_or_account | food_quality | late_delivery | payment_failure | refund_status | wrong_or_missing_item |
| --- | --- | --- | --- | --- | --- | --- |
| app_or_account | 28 | 0 | 1 | 1 | 0 | 0 |
| food_quality | 1 | 28 | 0 | 0 | 0 | 1 |
| late_delivery | 1 | 0 | 29 | 0 | 0 | 0 |
| payment_failure | 0 | 0 | 0 | 30 | 0 | 0 |
| refund_status | 1 | 0 | 0 | 1 | 27 | 1 |
| wrong_or_missing_item | 0 | 0 | 1 | 0 | 0 | 29 |

## MiniLM embeddings + PyTorch MLP

Embedding width: 384. Network: Linear(384,128) → ReLU → dropout(0.25) → Linear(128,64) → ReLU → Linear(64,6); Adam learning rate 0.001, weight decay 0.0001, 100 epochs, cross entropy on integer labels. Dropout and weight decay regularize the small network.

Training loss every 10 epochs:

| epoch | train_loss |
| --- | --- |
| 10 | 1.729729413986206 |
| 20 | 1.5763400793075562 |
| 30 | 1.2787303924560547 |
| 40 | 0.8722413182258606 |
| 50 | 0.5180602073669434 |
| 60 | 0.30257031321525574 |
| 70 | 0.1948820799589157 |
| 80 | 0.13968992233276367 |
| 90 | 0.11478057503700256 |
| 100 | 0.08461104333400726 |


Macro-F1: **0.9722**. The final training loss is 0.0846 and the held-out macro-F1 is 0.9722, so the learned distinctions generalize well on this fixed split. The decreasing training loss alone cannot rule out overfitting, but the close-to-perfect test confusion matrix shows little harmful train-versus-test gap here.

Confusion matrix, rows and columns ordered by class name:

| true / predicted | app_or_account | food_quality | late_delivery | payment_failure | refund_status | wrong_or_missing_item |
| --- | --- | --- | --- | --- | --- | --- |
| app_or_account | 29 | 0 | 0 | 1 | 0 | 0 |
| food_quality | 0 | 29 | 0 | 0 | 1 | 0 |
| late_delivery | 0 | 0 | 30 | 0 | 0 | 0 |
| payment_failure | 0 | 0 | 0 | 30 | 0 | 0 |
| refund_status | 1 | 0 | 0 | 0 | 28 | 1 |
| wrong_or_missing_item | 0 | 0 | 0 | 0 | 1 | 29 |

## Comparison and errors

| Classifier | Macro-F1 |
|---|---:|
| TF-IDF logistic | 0.9500 |
| MiniLM MLP | 0.9722 |

| Classifier | Category | TF-IDF F1 | MiniLM F1 |
|---|---|---:|---:|
| both | app_or_account | 0.9180 | 0.9667 |
| both | food_quality | 0.9655 | 0.9831 |
| both | late_delivery | 0.9508 | 1.0000 |
| both | payment_failure | 0.9677 | 0.9836 |
| both | refund_status | 0.9474 | 0.9333 |
| both | wrong_or_missing_item | 0.9508 | 0.9667 |

At least five distinct held-out errors:

| classifier | ticket_text | true_category | predicted_category | likely_cause |
| --- | --- | --- | --- | --- |
| MiniLM MLP | Cancelled my order last week and the money has not returned, also they packed the wrong item and forgot the extra side, this is urgent!!! | refund_status | wrong_or_missing_item | The message combines multiple requests (cancel, order, week, money), so the secondary concern can pull the prediction toward wrong_or_missing_item. |
| MiniLM MLP | the masala dosa I paid for is missing in the delivery, also I was promised a refund but nothing has come back to my account | wrong_or_missing_item | refund_status | The message combines multiple requests (masala, dosa, paid, miss), so the secondary concern can pull the prediction toward refund_status. |
| MiniLM MLP | cancelled my order last week and the money has not returned, also the app crashes every time I open the cart, thanks order #ORD000755 @support #worstservice | refund_status | app_or_account | The message combines multiple requests (cancel, order, week, money), so the secondary concern can pull the prediction toward app_or_account. |
| MiniLM MLP | The food was cold and tasted stale when it arrived, also i was promised a refund but nothing has come back to my account, this is urgent!!! | food_quality | refund_status | The message combines multiple requests (food, cold, tast, stale), so the secondary concern can pull the prediction toward refund_status. |
| MiniLM MLP | unable to update my delivery address in the application, also the wallet payment did not go through yet money is gone order #ORD001761 | app_or_account | payment_failure | The message combines multiple requests (unabl, updat, deliveri, address), so the secondary concern can pull the prediction toward payment_failure. |
| TF-IDF | refund shows processed but I have not received it in my bank, also transaction declined error but balance reduced, thanks | refund_status | payment_failure | The message combines multiple requests (refund, show, process, receiv), so the secondary concern can pull the prediction toward payment_failure. |
| TF-IDF | MY COLD COFFEE WAS NOT IN THE PACKAGE AT ALL, ALSO THE DELIVERY PARTNER IS TAKING FOREVER AND THE TRACKER IS STUCK order #ORD000288 @support #worstservice | wrong_or_missing_item | late_delivery | The message combines multiple requests (cold, coffe, packag, deliveri), so the secondary concern can pull the prediction toward late_delivery. |
| TF-IDF | FOUND A HAIR IN MY BUTTER NAAN, THIS IS UNHYGIENIC, ALSO THE APP CRASHES EVERY TIME I OPEN THE CART | food_quality | app_or_account | The message combines multiple requests (hair, butter, naan, unhygien), so the secondary concern can pull the prediction toward app_or_account. |

Choose TF-IDF logistic regression for routing because it clears the required 0.85 macro-F1, is much smaller to serve, and is easier to explain. The MLP is retained as a semantic comparison; its score is strong but has a heavier model dependency.
