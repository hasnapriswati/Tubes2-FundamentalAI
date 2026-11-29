import re
import requests

# =====================================================================
# CONFIGURATION
# =====================================================================
OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_TAGS_URL = "http://localhost:11434/api/tags"
GRAPHDB_URL = "http://localhost:7200/repositories/KDramaKG_v2"
MODEL_NAME = "qwen3:8b"

MAX_RETRIES = 2          # extra attempts if a query errors / returns 0 rows
MAX_LLM_ROWS = 25        # above this, answer is built deterministically (no LLM)
MAX_DISPLAY_ROWS = 50    # rows listed when the result set is large

OLLAMA_OPTIONS = {
    "temperature": 0,    # deterministic output -> stable SPARQL
    "num_ctx": 8192,
}

# =====================================================================
# ONTOLOGY CONFIGURATION
# =====================================================================
PREFIXES = """PREFIX : <http://www.semanticweb.org/hasnaputri/ontologies/2026/10/untitled-ontology-11/>
PREFIX k: <https://example.org/kdrama-ontology#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""

ONTOLOGY_SCHEMA = """
Classes:
- :Drama
- :Actor
- :Director
- :Screenwriter
- :Genre
- :Tag
- :ContentRating
- :OriginalNetwork
- :StreamingPlatform

Datatype properties:
- k:hasTitle
- k:hasName
- k:hasSynopsis
- k:hasReleaseYear
- k:hasEpisodeCount
- k:hasDuration
- k:hasScore
- k:hasRank
- k:hasPopularityRank
- k:hasWatcherCount
- k:hasAiredPeriod
- k:hasSourceURL

Object properties:
- :hasActor (Drama -> Actor)
- :directedBy (Drama -> Director)
- :writtenBy (Drama -> Screenwriter)
- :hasGenre (Drama -> Genre)
- :hasTag (Drama -> Tag)
- :hasContentRating (Drama -> ContentRating)
- :availableOn (Drama -> StreamingPlatform)
- :broadcasts (OriginalNetwork -> Drama)
"""

SYSTEM_PROMPT = (
    """You are an expert SPARQL query generator for a Korean Drama knowledge graph.

PREFIXES (already declared for you, do NOT write them):
  :    = <http://www.semanticweb.org/hasnaputri/ontologies/2026/10/untitled-ontology-11/>
  k:   = <https://example.org/kdrama-ontology#>
  xsd: = <http://www.w3.org/2001/XMLSchema#>

NAMESPACE RULES:
- Classes and object properties use ':'  (:Drama, :hasActor, :availableOn, ...).
- Datatype properties use 'k:'           (k:hasTitle, k:hasName, k:hasReleaseYear, ...).
- Never invent IRIs. Never use an undeclared prefix.

ONTOLOGY SCHEMA:
"""
    + ONTOLOGY_SCHEMA
    + """
QUERY RULES:
- Output exactly ONE SPARQL SELECT query. No explanations, no Markdown fences.
- Never use INSERT, DELETE, UPDATE, CONSTRUCT or DESCRIBE.
- Use SELECT DISTINCT.
- Drama results: select the title as ?title using k:hasTitle.
- People / genres / platforms / tags / networks: they are resources. To show them,
  select their name through k:hasName (e.g. ?actorName, ?platformName). Never select
  or filter on the raw resource (URI) itself.
- NEVER apply STR(), LCASE() or CONTAINS() to a URI/resource variable.
  Text filters must be applied to a k:hasTitle or k:hasName literal variable.
- To match a drama by name: bind k:hasTitle to ?title, then
  FILTER(CONTAINS(LCASE(?title), "lowercase title")).
- To match a person/platform/genre by name: bind k:hasName to a variable, then
  FILTER(CONTAINS(LCASE(?var), "lowercase name")).
- Numeric values (year, episode count, score): compare as numbers, e.g.
  FILTER(xsd:integer(?episodeCount) > 16). For scores use xsd:decimal.
- Respect property direction exactly as in the schema.
"""
)

# Few-shot examples, sent as real chat turns (much more reliable than
# examples buried inside one long prompt).
FEW_SHOT = [
    (
        "Which platforms stream Queen of Tears?",
        """SELECT DISTINCT ?platformName WHERE {
  ?drama k:hasTitle ?title ;
         :availableOn ?platform .
  ?platform k:hasName ?platformName .
  FILTER(CONTAINS(LCASE(?title), "queen of tears"))
}""",
    ),
    (
        "List dramas released in 2021.",
        """SELECT DISTINCT ?title WHERE {
  ?drama k:hasReleaseYear ?year ;
         k:hasTitle ?title .
  FILTER(xsd:integer(?year) = 2021)
}""",
    ),
    (
        "Which dramas have more than 16 episodes?",
        """SELECT DISTINCT ?title WHERE {
  ?drama k:hasEpisodeCount ?episodeCount ;
         k:hasTitle ?title .
  FILTER(xsd:integer(?episodeCount) > 16)
}""",
    ),
    (
        "Which dramas star Kim Soo-hyun?",
        """SELECT DISTINCT ?title WHERE {
  ?drama :hasActor ?actor ;
         k:hasTitle ?title .
  ?actor k:hasName ?actorName .
  FILTER(CONTAINS(LCASE(?actorName), "kim soo-hyun"))
}""",
    ),
    (
        "What genres does Crash Landing on You have?",
        """SELECT DISTINCT ?genreName WHERE {
  ?drama k:hasTitle ?title ;
         :hasGenre ?genre .
  ?genre k:hasName ?genreName .
  FILTER(CONTAINS(LCASE(?title), "crash landing on you"))
}""",
    ),
    (
        "Who directed Goblin?",
        """SELECT DISTINCT ?directorName WHERE {
  ?drama k:hasTitle ?title ;
         :directedBy ?director .
  ?director k:hasName ?directorName .
  FILTER(CONTAINS(LCASE(?title), "goblin"))
}""",
    ),
]


# =====================================================================
# HELPERS
# =====================================================================
class SparqlError(Exception):
    """GraphDB rejected the query (e.g. syntax error)."""


def ollama_chat(messages, timeout=300):
    """Send a chat request to Ollama and return the message text."""
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": OLLAMA_OPTIONS,
        },
        timeout=timeout,
    )
    response.raise_for_status()
    content = response.json().get("message", {}).get("content", "")

    # Remove any <think>...</think> block, just in case
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
    return content.strip()


def clean_sparql(content):
    """Strip fences / prefixes from the LLM output and attach trusted prefixes."""
    query = re.sub(r"```(?:sparql)?", "", content, flags=re.IGNORECASE).strip()

    # Remove PREFIX declarations generated by the model
    query = re.sub(r"(?im)^[ \t]*PREFIX[ \t]+[^\r\n]*(?:\r?\n|$)", "", query)

    match = re.search(r"\bSELECT\b", query, flags=re.IGNORECASE)
    if not match:
        raise RuntimeError("No SELECT query found in the model response.")

    query = query[match.start():].strip()
    return PREFIXES + query


# =====================================================================
# CONNECTION TEST
# =====================================================================
def test_connections():
    """Check whether Ollama and GraphDB are reachable."""
    ollama_response = requests.get(OLLAMA_TAGS_URL, timeout=10)
    ollama_response.raise_for_status()

    models = [m["name"] for m in ollama_response.json().get("models", [])]
    if MODEL_NAME not in models:
        raise RuntimeError(f"Model {MODEL_NAME} is not available. Found: {models}")

    graphdb_response = requests.get(GRAPHDB_URL + "/size", timeout=10)
    graphdb_response.raise_for_status()

    print("Ollama: Connected")
    print(f"Model: {MODEL_NAME}")
    print("GraphDB: Connected")
    print(f"Repository size: {graphdb_response.text} statements")


# =====================================================================
# NATURAL LANGUAGE -> SPARQL
# =====================================================================
def build_messages(question, feedback=None):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for q, sparql in FEW_SHOT:
        messages.append({"role": "user", "content": q})
        messages.append({"role": "assistant", "content": sparql})

    user_content = question
    if feedback:
        user_content = f"{question}\n\n{feedback}"
    messages.append({"role": "user", "content": user_content})
    return messages


def generate_sparql(question, feedback=None):
    """Convert a natural-language question into a SPARQL SELECT query."""
    content = ollama_chat(build_messages(question, feedback), timeout=180)
    if not content:
        raise RuntimeError("Ollama returned an empty SPARQL response.")
    return clean_sparql(content)


# =====================================================================
# EXECUTE SPARQL ON GRAPHDB
# =====================================================================
FORBIDDEN_KEYWORDS = [
    "insert", "delete", "clear", "drop",
    "load", "create", "move", "copy", "add",
]


def validate_read_only(query):
    """Reject write operations. Ignores string literals and uses word boundaries,
    so titles like 'Daddy' or 'Download' do not trigger false positives."""
    # Drop string literals, comments and IRIs before checking keywords
    stripped = re.sub(r'"(?:[^"\\]|\\.)*"', '""', query)
    stripped = re.sub(r"'(?:[^'\\]|\\.)*'", "''", stripped)
    stripped = re.sub(r"<[^>]*>", "<>", stripped)
    stripped = re.sub(r"(?m)#.*$", "", stripped).lower()

    # Allow PREFIX lines, then the query must start with SELECT
    body = re.sub(r"(?m)^\s*prefix\s+[^\n]*\n", "", stripped).strip()
    if not body.startswith("select"):
        raise ValueError("Only SPARQL SELECT queries are allowed.")

    for keyword in FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{keyword}\b", body):
            raise ValueError(f"Forbidden SPARQL keyword: {keyword}")


def execute_sparql(query):
    """Execute a read-only SPARQL SELECT query on GraphDB."""
    validate_read_only(query)

    response = requests.post(
        GRAPHDB_URL,
        data={"query": query},
        headers={"Accept": "application/sparql-results+json"},
        timeout=60,
    )

    if response.status_code >= 400:
        raise SparqlError(response.text.strip()[:500])

    return response.json()


def get_bindings(results):
    return results.get("results", {}).get("bindings", [])


def run_with_retry(question):
    """Generate + execute SPARQL; on a syntax error or empty result, ask the
    model to fix its own query (up to MAX_RETRIES times)."""
    feedback = None
    query, results = None, None

    for attempt in range(MAX_RETRIES + 1):
        if attempt > 0:
            print(f"  Retry {attempt}/{MAX_RETRIES}...")

        query = generate_sparql(question, feedback)

        print("\nGenerated SPARQL:")
        print(query)

        try:
            results = execute_sparql(query)
        except SparqlError as err:
            print(f"GraphDB error: {err}")
            feedback = (
                "Your previous query failed with this GraphDB error:\n"
                f"{err}\n\nPrevious query:\n{query}\n\n"
                "Write a corrected query. Remember: do not declare prefixes."
            )
            continue

        if get_bindings(results):
            return query, results

        print("Query returned 0 results.")
        feedback = (
            f"Your previous query returned 0 results:\n{query}\n\n"
            "Fix it. Do NOT apply STR()/CONTAINS() to URIs; match drama titles via "
            "k:hasTitle and other entities via k:hasName, and select human-readable "
            "names (?title, ?platformName, ?actorName, ...) instead of resources."
        )

    # Out of retries: return whatever we have (possibly empty)
    if results is None:
        results = {"results": {"bindings": []}}
    return query, results


# =====================================================================
# ANSWER GENERATION
# =====================================================================
def row_to_text(row):
    return " | ".join(row.values())


def generate_answer(question, query_results):
    """Generate an answer grounded in GraphDB results."""
    bindings = get_bindings(query_results)

    if not bindings:
        return "I could not find an answer in the Knowledge Graph."

    rows = [{k: v["value"] for k, v in row.items()} for row in bindings]
    result_count = len(rows)
    titles = [r["title"] for r in rows if "title" in r]

    # Large result sets: don't send to the LLM (slow + exceeds context window)
    if result_count > MAX_LLM_ROWS:
        shown = rows[:MAX_DISPLAY_ROWS]
        lines = "\n".join(f"- {row_to_text(r)}" for r in shown)
        note = ""
        if result_count > MAX_DISPLAY_ROWS:
            note = f"\n... and {result_count - MAX_DISPLAY_ROWS} more."
        return f"Found {result_count} results. Showing the first {len(shown)}:\n{lines}{note}"

    prompt = f"""You are a question-answering assistant for a Korean Drama Knowledge Graph.

USER QUESTION:
{question}

RETRIEVED DATA FROM GRAPHDB ({result_count} results):
{rows}

INSTRUCTIONS:
1. Answer the user's question naturally and concisely.
2. Mention ALL {result_count} retrieved results. Do not omit or merge any.
3. Use the exact names/titles as given.
4. Do not invent facts that are not in the retrieved data.
"""
    answer = ollama_chat([{"role": "user", "content": prompt}], timeout=180)
    if not answer:
        raise RuntimeError("Ollama returned an empty answer.")

    # Deterministic safety net: append any title the LLM left out
    missing = [t for t in titles if t.casefold() not in answer.casefold()]
    if missing:
        answer += "\n\nAdditional retrieved dramas:\n"
        answer += "\n".join(f"- {t}" for t in missing)

    return answer


# =====================================================================
# MAIN PROGRAM
# =====================================================================
def run_cli():
    print("\n" + "=" * 55)
    print("       K-DRAMA KNOWLEDGE GRAPH QA SYSTEM")
    print("=" * 55)
    print(f"Local LLM: {MODEL_NAME}")
    print("Knowledge Graph: KDramaKG_v2")
    print("\nAsk questions about Korean dramas!")
    print("Type 'exit' or 'quit' to stop. Ctrl+C cancels the current question.")
    print("=" * 55)

    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if question.lower() in ["exit", "quit"]:
            print("\nThank you for using K-Drama KGQA!")
            break

        if not question:
            print("Please enter a question.")
            continue

        try:
            print("\n[1/3] Generating SPARQL with Qwen3...")
            query, results = run_with_retry(question)

            print("\n[2/3] Retrieving information from GraphDB...")
            print(f"Retrieved {len(get_bindings(results))} result(s).")

            print("\n[3/3] Generating answer...")
            answer = generate_answer(question, results)

            print("\n" + "-" * 55)
            print("KGQA ANSWER")
            print("-" * 55)
            print(answer)
            print("-" * 55)

        except KeyboardInterrupt:
            print("\nCancelled. Ask another question.")
        except Exception as error:
            print(f"\nError: {error}")
            print("Please try another question.")


if __name__ == "__main__":
    try:
        test_connections()
        run_cli()
    except Exception as error:
        print(f"\nApplication startup failed: {error}")