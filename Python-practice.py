import json
from dotenv import load_dotenv
from flask import Flask, request, jsonify
from google import genai

load_dotenv()
client = genai.Client()
MODEL = "gemini-3.5-flash-lite"

app = Flask(__name__)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Recipe Generator</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 640px; margin: 2rem auto; padding: 0 1rem; line-height: 1.5; color: #222; }
  h1 { margin-bottom: .25rem; }
  .sub { color: #666; margin-top: 0; }
  label { display: block; margin-top: 1rem; font-weight: 600; }
  input, select { width: 100%; padding: .6rem; margin-top: .25rem; border: 1px solid #bbb; border-radius: 8px; font-size: 1rem; box-sizing: border-box; }
  .row { display: flex; gap: 1rem; }
  .row > div { flex: 1; }
  button { margin-top: 1.5rem; width: 100%; padding: .8rem; font-size: 1rem; border: 0; border-radius: 8px; background: #d9531e; color: white; cursor: pointer; }
  button:disabled { opacity: .6; cursor: wait; }
  #result { margin-top: 2rem; padding: 0 1.25rem 1rem; border: 1px solid #e3e3e3; border-radius: 12px; }
  #result:empty { display: none; }
  .error { color: #b00020; }
</style>
</head>
<body>
  <h1>Recipe Generator</h1>
  <p class="sub">Tell me what's in your kitchen.</p>

  <form id="form">
    <label for="ingredients">Ingredients (comma separated)</label>
    <input id="ingredients" placeholder="egg, tomato, onion" required>

    <label for="cuisine">Cuisine (optional)</label>
    <input id="cuisine" placeholder="Nepali, Italian, ...">

    <div class="row">
      <div>
        <label for="diet">Diet</label>
        <select id="diet">
          <option value="none">None</option>
          <option value="vegetarian">Vegetarian</option>
          <option value="vegan">Vegan</option>
          <option value="gluten-free">Gluten-free</option>
          <option value="high-protein">High-protein</option>
        </select>
      </div>
      <div>
        <label for="servings">Servings</label>
        <input id="servings" type="number" min="1" max="10" value="2">
      </div>
    </div>

    <button id="go" type="submit">Generate recipe</button>
  </form>

  <div id="result"></div>

<script>
  const form = document.getElementById("form");
  const out = document.getElementById("result");
  const btn = document.getElementById("go");

  function el(tag, text, parent) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    parent.appendChild(node);
    return node;
  }

  function showError(message) {
    out.innerHTML = "";
    el("p", message, out).className = "error";
  }

  function showRecipe(r) {
    out.innerHTML = "";
    el("h2", r.name, out);
    el("p", "Time: " + r.time, out);
    el("h3", "Ingredients", out);
    const ul = el("ul", "", out);
    (r.ingredients || []).forEach(i => el("li", i, ul));
    el("h3", "Steps", out);
    const ol = el("ol", "", out);
    (r.steps || []).forEach(s => el("li", s, ol));
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    btn.disabled = true;
    btn.textContent = "Cooking...";
    out.innerHTML = "";

    try {
      const res = await fetch("/recipe", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ingredients: document.getElementById("ingredients").value,
          cuisine: document.getElementById("cuisine").value,
          diet: document.getElementById("diet").value,
          servings: document.getElementById("servings").value
        })
      });
      const data = await res.json();
      if (res.ok) {
        showRecipe(data);
      } else {
        showError(data.error || "Something went wrong.");
      }
    } catch (err) {
      showError("Could not reach the server.");
    } finally {
      btn.disabled = false;
      btn.textContent = "Generate recipe";
    }
  });
</script>
</body>
</html>"""


def build_prompt(ingredients, cuisine, diet, servings):
    return f"""Create a simple, beginner-friendly recipe using these ingredients: {', '.join(ingredients)}.
Cuisine: {cuisine}
Diet: {diet}
Servings: {servings}

Reply with JSON only, in exactly this shape:
{{"name": "...", "time": "...", "ingredients": ["amount and item", "..."], "steps": ["...", "..."]}}"""


@app.get("/")
def home():
    return PAGE


@app.post("/recipe")
def recipe():
    data = request.get_json(silent=True) or {}

    ingredients = [i.strip() for i in str(data.get("ingredients", "")).split(",") if i.strip()]
    if not ingredients:
        return jsonify(error="Please enter at least one ingredient."), 400

    cuisine = str(data.get("cuisine", "")).strip() or "any"
    diet = str(data.get("diet", "")).strip() or "none"
    try:
        servings = int(data.get("servings", 2))
    except (TypeError, ValueError):
        servings = 2

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=build_prompt(ingredients, cuisine, diet, servings),
            config={"response_mime_type": "application/json"},
        )
        return jsonify(json.loads(response.text))
    except json.JSONDecodeError:
        return jsonify(error="The AI replied in an unexpected format. Please try again."), 502
    except Exception as e:
        return jsonify(error=f"Something went wrong: {e}"), 500


if __name__ == "__main__":
    app.run(debug=True)