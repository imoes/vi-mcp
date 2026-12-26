# Qwen4 selection on the merged catalog

Exploratory, after §4.23. All 139 valid development rows, aligned source pages. Primary metric
is target page within the four Qwen4 choices versus the recorded top four distinct pages.
Also report first rank, gains and losses, page-cluster sign flips and token usage.
Filter inactive objects before showing text, append up to 30 new pages, one snippet per page,
144 normalized characters. Keep historical order as a prior. Only local ordinal numbers and
snippets are visible, with no gold or page IDs. Temperature zero, thinking disabled, grammar.
On duplicate picks keep first occurrences and fill from original order. Report such repairs.
A secondary conservative variant keeps three historical pages and uses the best remaining
Qwen4 choice. No production changes or online training.
