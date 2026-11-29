# Telegram AI Bot

Telegram AI Bot is a large language model (LLM) project for two common moments in a chat: someone shares an article you want to skim, or a snippet of code you want to understand. The bot’s purpose is to turn either message into a short explanation you can read in Telegram.

## Link summaries

Given a link to an article, the goal is to explain what the author is saying and which details support the main point. A useful summary preserves qualifications that matter. For example, if an article reports that caching sped up repeated requests, the summary should make clear that the first request still took the same amount of time.

## Code explanations

Given a code snippet, the goal is to explain what goes in, how the code transforms it, and what comes out. A small example can make an unfamiliar expression easier to follow.

### Illustrative exchange

**Message**

```python
scores = [58, 74, 91, 63]
passing = [score for score in scores if score >= 70]
```

**Example explanation**

> This builds a new list containing the scores that are at least 70. It checks each score in order, so `passing` becomes `[74, 91]`. The original `scores` list keeps all four values.

## Project background

This was my first AI portfolio project. I chose two focused tasks so I could judge each reply against its source: does the summary capture the article’s point, and does the explanation match what the code does?
