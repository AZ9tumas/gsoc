import json
import os

def find_projects_by_category(year, categories):
    """
    Parses a GSoC JSON file for a given year to find projects matching
    a list of specified categories and prints their details.

    Args:
        year (int): The GSoC year. The corresponding file 'YEAR.json' must exist.
        categories (list): A list of category keywords to search for.
    """
    file_path = f'{year}.json'
    if not os.path.exists(file_path):
        print(f"Error: {file_path} not found. Please ensure the file is in the same directory.")
        return

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from {file_path}.")
        return
    except Exception as e:
        print(f"An error occurred while reading the file: {e}")
        return

    print(f"--- Analyzing GSoC {year} Projects ---\n")

    # Lowercase all categories for case-insensitive matching
    lower_categories = [cat.lower() for cat in categories]
    found_projects = False

    # Iterate through each organization in the JSON data
    for org in data.get('organizations', []):
        org_name = org.get('name', 'N/A')
        org_technologies = org.get('technologies', [])
        org_topics = org.get('topics', [])
        org_description = org.get('description', '').lower()
        org_category = org.get('category', '').lower()

        # Iterate through each project within the organization
        for project in org.get('projects', []):
            project_title = project.get('title', 'N/A')
            project_desc = project.get('description', '').lower()
            project_short_desc = project.get('short_description', '').lower()

            # Combine all searchable text fields into one string for easier searching
            searchable_text = ' '.join([
                project_title.lower(),
                project_desc,
                project_short_desc,
                org_description,
                org_category,
                ' '.join(org_technologies).lower(),
                ' '.join(org_topics).lower()
            ])

            matched_categories = set()
            # Check if any of the user-defined categories are in the project's data
            for category in lower_categories:
                # Use ' in ' for broader matching within descriptions
                if category in searchable_text:
                    matched_categories.add(category)

            # If we found any matches, print the project details
            if matched_categories:
                found_projects = True
                print(f"Project Title: {project_title}")
                print(f"Organization: {org_name}")
                # Capitalize the first letter for better display
                print(f"Matched Categories: {', '.join(cat.capitalize() for cat in matched_categories)}")
                print(f"Required Skill Set: {', '.join(org_technologies) if org_technologies else 'Not specified'}")
                print("-" * 40)

    if not found_projects:
        print("No projects found matching the specified categories for this year.")

def main():
    """
    Main function to define categories and run the project finder.
    """
    # List of categories to search for
    target_categories = [
        "Artificial Intelligence", "AI",
        "Machine Learning", "ML",
        "Deep Learning", "DL",
        "Algorithm Design",
        "Web Development",
        "App Development",
        "Game Development",
        "Language Design",
        "Agentic AI",
        "Generative Adversarial Networks", "GANs",
        "Retrieval-Augmented Generation", "RAGs"
    ]
    
    # The year corresponding to the JSON file provided
    year_to_analyze = 2023
    
    find_projects_by_category(year_to_analyze, target_categories)

if __name__ == "__main__":
    main()
