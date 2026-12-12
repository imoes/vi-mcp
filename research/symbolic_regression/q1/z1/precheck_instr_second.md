You get items.json: a list of {"item", "question", "paragraph", "value"}. For each: is the value a correct answer to the question according to the paragraph alone?

- true: the paragraph states it, or it follows directly. A shorter or longer form of the right name, or a place that contains or lies within the right one as the paragraph says, is true.
- false: anything else. A claim the paragraph calls doubtful ("possibly", "some say") is false.
- Several items can share one question; judge each value for itself, both can be true.
- Use nothing you know from elsewhere. Use no tools except reading items.json and writing your answer. Read every paragraph yourself; write no program that answers.

Write labels.json in the same directory: {"H001.0": true, "H001.1": false, ...}, one entry per item.
