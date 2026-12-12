You get items.json: a list of {"item", "question", "paragraph"}. Answer each question from its paragraph alone.

- Give the exact words of the paragraph. If several values are correct, give every one of them.
- If the paragraph does not state the answer and it does not follow directly from it, give an empty list.
- A claim the paragraph calls doubtful ("possibly", "some say") is not stated.
- Use nothing you know from elsewhere. Use no tools except reading items.json and writing your answer. Read every paragraph yourself; write no program that answers.

Write labels.json in the same directory: {"H001": ["value", ...], "H002": [], ...}, one entry per item.
