# Discord Activities & Tutorials agent

A LangGraph agent that answers questions about building Discord Activities and following the Discord developer tutorials. It uses RAG over the [discord-api-docs](https://github.com/discord/discord-api-docs) repo. Like the lab, everything runs locally with Ollama.

Tools:
- `search_discord_docs(query)`: RAG over `developers/activities/**/*.mdx` and `developers/tutorials/*.mdx`
- `get_time(timezone)`: current date and time
- `get_discord_status()`: live status from discordstatus.com (bonus 3)

## How to run

```bash
ollama pull qwen3:4b-instruct
ollama pull nomic-embed-text

git clone --depth 1 https://github.com/discord/discord-api-docs.git
pip install -r requirements.txt

jupyter notebook rag_notebook.ipynb   # run all cells: builds the Chroma DB (deliverables 1-5)
python run_samples.py                 # deliverables 6 and 7 -> graph.png, outputs/traces.md
streamlit run app.py                  # bonus 2
```

Files:

| File | What it does |
|---|---|
| `rag_notebook.ipynb` | load, clean, chunk, embed, store in Chroma, sample retrievals (+ CLIP images) |
| `clean_mdx.py` | the cleaning rules used by the notebook |
| `images.py` | CLIP image index (bonus 1) |
| `settings.py` | model names, `ChatOllama` and `OllamaEmbeddings` |
| `agent.py` | tools and the LangGraph agent |
| `run_samples.py` | sample questions against the agent |
| `app.py` | Streamlit app |

## 1. Chunking method

(Code and output: section 3 of `rag_notebook.ipynb`.)

I split every page at its `##` and `###` headings, so one chunk is one section of the docs, like section 14 of the lab. A section longer than 3000 characters is split again with `RecursiveCharacterTextSplitter` (3000 chars, 200 overlap). It tries to break at paragraphs first, so code blocks usually stay in one piece.

Each chunk starts with `[Page title > Heading > Subheading]`, so it still makes sense on its own. For example, a chunk that only says "paste it as `DISCORD_REDIRECT_URI` in your `.env`" still says it comes from the Linked Roles tutorial. Headings inside code blocks are ignored, because a `## comment` in a shell script is not a section. Chunks shorter than 40 characters are dropped (they are empty headings).

Why: the docs are already organised by topic under their headings ("Using External Resources", "URL Mapping", "Configure your app"...). Splitting there keeps a topic and its code example together. Fixed-size chunks would cut them apart.

Result: 195 chunks from 18 pages, about 870 characters on average (max about 3100).

Why 3000: I started with 1200, then tried 2000. Both cut the "Configure your app" section of the Linked Roles tutorial (about 2400 characters) in two. The small half with the `.env` example then came only 7th in the search, so the agent never saw it and made the variables up. With 3000 the whole section is one chunk and it comes 2nd. `nomic-embed-text` reads up to 8192 tokens, so a 3000-character chunk (about 800 tokens) is no problem.

## 2. Chunk cleaning

Rules in `clean_mdx.py`, with a before/after example in section 2 of the notebook. Everything is cleaned **only outside code blocks**. The code is kept exactly as it is, because the answer to "give me the .env variables" is a code block.

| What | What I do | Why |
|---|---|---|
| YAML frontmatter (`---\ntitle: ...\n---`) | removed; the title goes in the chunk header, the description is kept as the first sentence | the YAML keys are noise, but the title and description are useful |
| `import {LinkButton} from '/snippets/...'` and icon imports | removed | Mintlify build lines, not content |
| `<Info>`, `<Warning>`, `<Tip>` | tag removed, text kept with a `Note:` / `Warning:` prefix | these boxes often hold the important part |
| `<Card title="X" href="...">`, `<Accordion title=...>`, `<Step title=...>` | replaced by the title, body kept | the title is real content, `href`/`icon`/`cols` are not |
| `<CardGroup>`, `<Steps>`, `<Tabs>`, `<LinkButton>` | removed | layout only |
| `<ManualAnchor/>`, `<YouTubeEmbed/>`, `<...Icon/>`, `<iframe>` | removed | no text |
| links `[text](/developers/...)` | only `text` kept | relative URLs mean nothing to the embedding model. The page URL is in the chunk metadata for citations |
| images `![alt](/images/...)` | replaced by `[Image: alt]`, path saved for the CLIP index | the alt text is a small hint, the image itself goes to bonus 1 |
| `---` lines, `{/* comments */}`, extra blank lines | removed | noise |

The components are removed by name and not with a regex like `<[A-Z]...>`. The text contains placeholders like `<YOUR CLIENT ID>`, and a generic regex would delete them too.

## 3. Embedding model

`nomic-embed-text` through Ollama, the same model as in the lab. It's local, free, has 768 dimensions and an 8192-token context, so long chunks aren't cut.

For bonus 1 I use CLIP (`ViT-B-32` from `open_clip`), which puts images and text in the same vector space.

## 4. Vector DB and distance metric

**Chroma**, saved to disk in `./chroma_db`, with **cosine** distance (`collection_metadata={"hnsw:space": "cosine"}`). Chroma's default is L2. I changed it because cosine is the metric used for text embeddings (lab section 13): only the direction of the vector matters, not its length.

There are two collections: `discord_docs` (text chunks) and `discord_images` (CLIP vectors of the screenshots).

## 5. Sample questions and retrieved context

See section 6 of [rag_notebook.ipynb](rag_notebook.ipynb) for the full chunks.

Top 3 chunks for each question (distance = 1 - cosine, lower is better):

**CSP question**: "My embedded web app inside Discord gets blocked by the browser's Content Security Policy..."

| distance | page | section |
|---|---|---|
| 0.266 | activities/building-an-activity.mdx | Step 5 > Calling external resources from your activity |
| 0.286 | activities/development-guides/networking.mdx | Security Considerations |
| 0.289 | activities/development-guides/networking.mdx | Using External Resources |

The first chunk says to be aware of the Discord proxy to avoid CSP issues, and "Using External Resources" explains the fix: requests go through the Discord proxy, so you add a URL Mapping in the Developer Portal (or patch the URLs with `patchUrlMappings`).

**Invalid Shard**: "What is the Gateway Close Event code for Invalid Shard, and can you reconnect?"

| distance | page | section |
|---|---|---|
| 0.422 | activities/development-guides/multiplayer-experience.mdx | Validating Proxy Request Headers |
| 0.423 | activities/development-guides/networking.mdx | Security Considerations |
| 0.429 | activities/development-guides/multiplayer-experience.mdx | Validating Proxy Request Headers |

None of these is about the Gateway (they only match words like "invalid" and "request"), and the distances are higher than for the other questions.

**Linked Roles, turn 1**: "What are Linked Roles in Discord?"

| distance | page | section |
|---|---|---|
| 0.181 | tutorials/configuring-app-metadata-for-linked-roles.mdx | (intro) |
| 0.257 | tutorials/configuring-app-metadata-for-linked-roles.mdx | Trying it out > Acquiring the role |
| 0.283 | activities/development-guides/networking.mdx | (intro) |

**Linked Roles, turn 2**: the agent searches something like "linked roles tutorial .env variables"

| distance | page | section |
|---|---|---|
| 0.311 | tutorials/configuring-app-metadata-for-linked-roles.mdx | (intro) |
| 0.326 | tutorials/configuring-app-metadata-for-linked-roles.mdx | Running your app > Configure your app |
| 0.351 | tutorials/configuring-app-metadata-for-linked-roles.mdx | Trying it out |

"Configure your app" is the chunk with the `.env` file (`DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `DISCORD_TOKEN`, `DISCORD_REDIRECT_URI`, `COOKIE_SECRET`).

**"What's today's date?"** and **"Hi, what can you help me with?"** don't use the docs.

**Images (CLIP bonus)**: "connect accounts for linked roles" returns the *Connect accounts* screenshot (0.359 similarity), and "url mapping settings in the developer portal" returns *Configuring your URL Mapping* (0.369). 43 images were embedded.

Note on the Invalid Shard question: close code 4010 (Invalid shard, reconnect = false) is documented in `developers/topics/opcodes-and-status-codes.mdx` and `developers/events/gateway.mdx`, which are not part of the Activities and Tutorials pages I indexed. The vector DB still returns its 4 closest chunks, but none of them is about the Gateway. The agent should say the docs don't cover it instead of making something up.

## 6. The agent

The agent is the ReAct loop from lab section 9: `agent` node -> `tools_condition` -> `ToolNode` -> back to `agent`. The `InMemorySaver` checkpointer gives each `thread_id` its own memory, so in the 2-turn Linked Roles question the agent knows what "that tutorial" means.

Model: `qwen3:4b-instruct` through Ollama (`temperature=0`, `num_ctx=16384`), like the lab.

![graph](graph.png)

**Problem I ran into:** after a few questions in the same chat, the 4B model stopped calling tools and answered from memory (for example it said Invalid Shard is code "4001", and it said the tutorial has no `.env` variables). The system prompt was still there, the chat was only about 1700 tokens, so it was not a context problem. I also tried `qwen3:8b` and it did the same thing. What fixed it was repeating a short reminder next to every new question, only in what the model sees, not in the saved memory:

```python
REMINDER = "(Reminder: if this is about Discord, call search_discord_docs, even if it was discussed before. If the message mentions today, the date or the time, call get_time too, in the same step. You don't know today's date.)"
```

"In the same step" matters: without it the model searched the docs and then forgot to call `get_time`, and wrote a made-up date. With it, the model calls both tools at once.

## 7. Agent traces

Full answers: [outputs/traces.md](outputs/traces.md) (made by `python run_samples.py`).

| Question | Tools called (arguments) | Answer |
|---|---|---|
| CSP blocking my backend fetch | `search_discord_docs("Content Security Policy embedded web app fetch external backend API")` | Activities run behind the Discord proxy. Add a URL Mapping in the Developer Portal and use `patchUrlMappings`. Cites the Networking guide. |
| Invalid Shard close code | `search_discord_docs("Gateway Close Event code Invalid Shard and reconnection")` | "The docs don't cover it." Correct, the Gateway page is not indexed. |
| What's today's date? | `get_time("UTC")` | Thursday, 10 December 2026 |
| What are Linked Roles? | `search_discord_docs("Linked Roles in Discord")` | Roles that need a connected 3rd-party account that meets criteria; the app defines role connection metadata and uses the `role_connections.write` OAuth2 scope. |
| `.env` for that tutorial + today's date (same thread) | `search_discord_docs(".env variables for linked roles tutorial")` and `get_time("UTC")` | A `.env` block with a date header and the 5 variables from the tutorial: `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `DISCORD_TOKEN`, `DISCORD_REDIRECT_URI`, `COOKIE_SECRET` |
| Hi, what can you help me with? | none | A greeting |
| Is Discord down? (bonus 3) | `get_discord_status()` | All systems operational |

Mistakes that are still there:
- The Linked Roles answer ends with "the role remains even after the invite expires". That sentence comes from the Community Invites tutorial, which the search also returned. The small model mixed two chunks.
- The "Hi" answer is just a greeting and doesn't list what the agent can do.

## Bonus

1. **Images:** the screenshots referenced by the Activities and Tutorials pages are embedded with CLIP into a second Chroma collection. `search_discord_docs` also searches it and adds matching screenshot links to its result. SVG files are skipped because PIL can't open them.
2. **App:** `streamlit run app.py`
3. **Live API tool:** `get_discord_status()` calls `https://discordstatus.com/api/v2/summary.json`.
