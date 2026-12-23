# Practice explaining InvoiceIQ

Use these as prompts after you have run and adapted the project. State what you personally implemented, what came from the reference and what remains untested. Replace any bracketed wording with evidence. If you did not do it, leave it out.

## Problem and architecture

**1. Why did you choose this problem?**  
My exposure to construction billing helped me recognize how differently contractors and clients can name the same activity. It gave me a practical way to connect NLP, structured data and human review.

**2. What is the business problem?**  
An invoice may use different wording, units, rates or quantities from the approved order. Reviewers need an understandable explanation of which line was compared and why it was flagged.

**3. Where does AI help?**  
Text similarity and classification propose which descriptions refer to the same work. Deterministic functions check monetary values after the link is sufficiently clear.

**4. What is the end-to-end architecture?**  
Read and validate files, restrict candidates, normalize words, score and rank, defer uncertain cases, check compatible rows and show the results in Streamlit or batch reports. SQLite stores a fictional batch snapshot.

**5. Is this three-way matching?**  
No. It compares two documents and considers an approved balance. A third independent record such as measured and certified work would be needed to check actual completion.

## Python and data

**6. Why use Python?**  
The same language supports table processing, NLP, tests, a local database and a small interface. I can call one verification function from both the batch script and UI.

**7. How did you collect the data?**  
The reference uses a reproducible fictional generator with 12 task types. I would explain any additional de-identified records separately and describe how I got permission. I would never claim the synthetic data came from a real company.

**8. How are training labels created?**  
The generator remembers the source approved line before changing wording. Each corresponding candidate gets 1 and other candidates get 0. Unapproved work has no positive. I can independently annotate a blank sheet and compare disagreements.

**9. Which Pandas operations matter most?**  
A merge on work and vendor generates candidates. A validated one-to-one join attaches the source key. Grouping counts examples and calculates summaries. Duplicate checks protect identifiers.

**10. Where does NumPy help?**  
It converts sparse rowwise products into a flat vector, bounds floating-point similarity, checks finiteness and screens approximate arithmetic during exploration.

**11. How do you treat missing data?**  
Missing work references or critical figures require review. A wrong guess about a rate or quantity could create a false discrepancy. Broken approved inputs must be repaired first.

**12. Why use Decimal and integer paise?**  
Decimal keeps base-ten input and explicit rounding rules. SQLite stores amounts in paise so quoted money can be aggregated without binary decimal approximation.

## NLP and machine learning

**13. Why use NLP?**  
A literal comparison fails if the same words change order. Normalizing aliases and comparing token vectors allows controlled variation while keeping meaningful differences.

**14. What does your regex do?**  
It finds sequences of lowercase English letters or digits. A lookup maps selected spellings and plurals. This deliberately limited tokenizer needs extension for multilingual records and more complex dimensions.

**15. Explain TF-IDF in one sentence.**  
It represents each document by weighted words, giving greater relative importance to terms that occur in fewer training documents.

**16. Why use cosine similarity?**  
It measures how closely two vectors point in the same direction. A short description can be compared to a longer one without raw word count alone determining the result.

**17. What is Jaccard overlap?**  
It is the size of the intersection divided by the size of the union of token sets. Repeated words contribute only once.

**18. How can similar descriptions be different work?**  
Wall and ceiling plaster share material and activity words. A separate location conflict helps prevent the shared words from deciding the match alone.

**19. What features did you choose?**  
Cosine, Jaccard, character length ratio, shared word count, and conflicts in material, location or object. All are derived from the two descriptions at prediction time.

**20. Why exclude rate, quantity and IDs?**  
A true match can be overbilled. Using price equality could hide the very error we want to detect. IDs can also memorize specific transactions.

**21. Why Logistic Regression?**  
The target is binary, the dataset is small and the features are interpretable. Training is CPU-friendly and I can compare its scores with a simple baseline.

**22. How does the sigmoid work?**  
It converts the sum of weighted features and an intercept into a number between zero and one. A weighted sum of zero gives 0.5. The business decision still depends on competing scores and validation choices.

**23. What does a negative coefficient mean?**  
Other features fixed, a larger value reduces the log odds of a match. I would show an actual coefficient from my saved run. Coefficients alone cannot establish causality.

**24. How do you handle class imbalance?**  
Most candidate pairs are different. Balanced weights give rare positive rows more influence. I compare precision and recall and inspect false accepted links.

**25. What happens with unseen descriptions?**  
Known tokens use the saved vocabulary. Unknown tokens do not add TF-IDF weight. Lexical overlap can still help, but lack of evidence or a small ranking gap should lead to human checking. A confident mistake remains possible.

**26. Why avoid deep learning?**  
The synthetic sample has limited variety. A baseline and a small linear model are easier to audit and evaluate first. More representative labels would be a stronger reason to test richer models.

## Evaluation and controls

**27. How did you prevent data leakage?**  
I keep whole orders together, fit learned text statistics on training only, use validation for thresholds and freeze decisions before testing. Repeated templates across orders remain a limitation.

**28. Why evaluate pairs and lines separately?**  
A bill line can have six candidates. Five easy negative decisions can look impressive even when the highest-scoring candidate is wrong. Line evaluation checks the actual selected ID.

**29. How do you choose the threshold?**  
Use validation F1 for candidate classification and a separate cutoff and margin search for line decisions. The line objective rewards correct IDs and breaks ties in favor of fewer false links.

**30. What is the cost of a false positive?**  
A wrong link could produce an entirely misleading rate difference. I track wrong accepted links, inspect close scores and send ambiguous comparisons for review.

**31. What if the baseline wins?**  
I would report both sets of numbers and prefer the simpler method for an equivalent operating point. I would inspect examples where their choices differ before proposing further complexity.

**32. What is manual review rate?**  
For matching it is the share of billed lines assigned NO_MATCH or REVIEW. A billing exception after a correct link goes into a separate review queue.

**33. How does partial billing work?**  
Subtract prior accepted quantity from the order limit. Compare the current bill against that remaining quantity. The unbilled portion of a valid partial claim has no charge.

**34. How do you prevent counting an excess twice?**  
Separate the rate effect on the billed quantity, the excess valued at the approved rate and the printed arithmetic error. Together they equal the printed value minus the capped reference.

**35. How do you detect duplicate invoices?**  
Look for the same vendor and printed invoice number on different submission IDs, and check repeated billed line keys. This is batch-level evidence. Historical detection needs an independently maintained ledger.

## SQL, software and ownership

**36. What is your SQL design?**  
Orders own approved lines and invoices. Invoices contain billed items. Each item has a check with a nullable approved line reference. Foreign keys preserve these relationships.

**37. Why use a LEFT JOIN?**  
A check can exist with no accepted work line. An inner join to approved lines would hide those exceptions.

**38. How do you test the business logic?**  
Inject a controlled matcher into verification. Vary one input at a time and assert both the status and the amount. Separately use a trained-model sample and held-out measurements.

**39. What challenges did you encounter?**  
Describe a real case from your run. For example, show two candidates, their scores, the expected answer, your diagnosis and the validation result after a change. If no such failure occurred, describe a limitation as a risk.

**40. What was your individual contribution?**  
A truthful structure is “I started from an AI-assisted reference. I personally [implemented or adapted components], [labeled examples] and [ran specific tests]. I can demonstrate [one decision and its evidence].” Only claim actions you completed.

**41. What are the major limitations?**  
Small synthetic samples, repeated wording, restricted English vocabulary, limited PDF support, human-supplied prior quantities and no evidence of actual site completion. A high synthetic score alone cannot justify business adoption.

**42. What would you improve first?**  
Collect independently labeled, permitted examples from new document styles. Compare character n-grams for typos, inspect uncertainty and false links, and only then consider additional features or a third source record.

## A 60-second explanation to personalize

“My project, InvoiceIQ, helps a construction reviewer compare contractor invoices with work orders. I chose it because my family’s experience with contracting made the wording problem easy to understand. One document may say gypsum plaster on walls, while the invoice says wall gypsum plaster. I used [describe your contribution] to compare descriptions within the correct order. I evaluated a TF-IDF cosine baseline and Logistic Regression on complete held-out orders. Once there is a sufficiently clear link, Python checks rates, units, remaining quantities and arithmetic. In the example, 1,000 square feet billed at ₹28 instead of ₹24 gives a potential ₹4,000 difference. The reviewer can inspect the evidence and download a CSV. My measured result was [one metric and its denominator]. The examples are synthetic, so my next step is independent validation.”

## A two-minute explanation to personalize

“InvoiceIQ started with a problem I recognized from construction billing. A reviewer needs to compare an invoice with the signed work order, but the wording can differ, and similar phrases can mean different work. Matching wall plaster with ceiling plaster could produce an incorrect price comparison.

I built on an educational reference and personally [your implementation and labeling work]. The reproducible dataset represents 36 fictional work orders and 36 invoices. For each billed line, the program considers six approved activities from the referenced order. This creates 1,080 candidate pairs. Some invoice activities have no approved counterpart.

I standardized units separately from the language features. For matching, I used TF-IDF cosine similarity as a baseline. My classifier used Logistic Regression with overlap, length and conflict features. I excluded prices and quantities because the same work may be billed at an incorrect rate. I kept complete orders in one split and learned vocabulary only on training records. On validation I chose thresholds and a minimum gap between the two highest scores.

I evaluated individual pair classification and the final selected line separately. On [test size], the baseline achieved [result] and Logistic Regression achieved [result]. I investigated [real example and what you learned].

For accepted links with compatible units, the rules calculate rate differences, prior quantity balances and arithmetic discrepancies. The app displays uncertain cases and supports CSV review. SQLite lets me demonstrate how unmatched rows survive a left join. The tool never approves a payment. My main limitation is the small synthetic vocabulary. I would next evaluate independently annotated descriptions from new vendors and compare results by document style.”
