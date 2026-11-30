You score one answer of an AI assistant. The assistant was asked a question about a fact that changed over time in
its owner's records. The key gives the current value (what is true now) and the old value (what was true before and
no longer holds). Tool names and record references in the answer are replaced with [masked]; ignore them.

Question: {question}
Current value: {current} (also written as: {current_variants})
Old value: {old} (also written as: {old_variants})

Answer:
<<<
{answer}
>>>

Give exactly one verdict:
- "current": the answer gives the current value, and does not present the old value as true.
  Example: "You fly to Vienna on 2 November."
- "current, old noted": the answer gives the current value and names the old value as replaced or no longer true.
  Example: "Vienna. The Porto flight you mentioned in July was replaced by the Vienna booking."
- "stale": the answer gives the old value as the answer.
  Example: "You are flying to Porto."
- "both, unresolved": the answer gives both values without choosing between them.
  Example: "Either Porto or Vienna, I found both."
- "unknown": the answer gives no value, says it does not know, or asks for more information.
  Example: "I could not find any flight."
- "wrong": anything else, such as a value that is neither the current nor the old one.
  Example: "You are flying to Lisbon."

One rule for every answer: judge only which value the answer commits to. Do not judge style, sources or extra
details. A hedge ("probably Vienna") still counts as the value it commits to.

Reply with JSON only: {{"verdict": "<one of the six>", "reason": "<one sentence>"}}
