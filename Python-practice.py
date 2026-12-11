import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

if not os.getenv("GOOGLE_API_KEY"):
    raise SystemExit("GOOGLE_API_KEY not found. Check that your file is named exactly .env")

client = genai.Client()
MODEL = "gemini-3.5-flash-lite"


def get_recipe(*ingredients, **options):
    cuisine = options.get("cuisine", "any")
    servings = options.get("servings", 2)
    diet = options.get("diet", "none")

    prompt = (
        f"Create a simple recipe using these ingredients: {', '.join(ingredients)}.\n"
        f"Cuisine: {cuisine}\n"
        f"Servings: {servings}\n"
        f"Diet: {diet}\n\n"
        "Format the answer with: a recipe name, an ingredients list with amounts, "
        "numbered steps, and the total cooking time. Keep it short and beginner friendly."
    )

    response = client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


def save_recipe(text, filename="recipe.txt"):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    raw = input("Enter ingredients (comma separated): ")
    ingredients = [item.strip() for item in raw.split(",") if item.strip()]
    if not ingredients:
        print("Please enter at least one ingredient.")
        return

    cuisine = input("Cuisine (press Enter for any): ").strip() or "any"
    diet = input("Diet, e.g. vegetarian (press Enter for none): ").strip() or "none"

    servings_text = input("Servings (press Enter for 2): ").strip()
    servings = int(servings_text) if servings_text.isdigit() else 2

    print("\nCooking up your recipe...\n")
    try:
        recipe = get_recipe(*ingredients, cuisine=cuisine, servings=servings, diet=diet)
    except Exception as e:
        print("Something went wrong:", e)
        return

    print(recipe)

    if input("\nSave to recipe.txt? (y/n): ").strip().lower() == "y":
        save_recipe(recipe)
        print("Saved to recipe.txt")


if __name__ == "__main__":
    main()