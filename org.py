import sys
import json
import os

def sort_and_print_orgs_by_project_count(year):
    """
    Parses a GSoC JSON file for a given year, sorts the organizations
    by the number of projects in descending order, and prints the results.

    Args:
        year (int): The GSoC year. The corresponding file 'YEAR.json' must exist.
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

    organizations = data.get('organizations', [])
    if not organizations:
        print(f"No organizations found in {file_path}.")
        return

    # Sort the organizations based on 'num_projects' in descending order.
    # A lambda function is used to specify the sorting key.
    # We use .get('num_projects', 0) to handle cases where the key might be missing.
    try:
        sorted_orgs = sorted(organizations, key=lambda org: org.get('num_projects', 0), reverse=True)
    except TypeError:
        print("Error: 'num_projects' key contains non-integer values. Cannot sort.")
        return
        
    print(f"--- GSoC {year} Organizations by Project Count ---\n")
    
    # Print the header for the table
    print(f"{'Rank':<5} | {'Organization Name':<60} | {'Projects'}")
    print("-" * 80)

    # Iterate through the sorted list and print each organization's details
    for i, org in enumerate(sorted_orgs):
        rank = i + 1
        name = org.get('name', 'N/A')
        num_projects = org.get('num_projects', 0)
        print(f"{rank:<5} | {name:<60} | {num_projects}")

def main():
    """
    Main function to handle command-line arguments and initiate the sorting.
    """
    # Check if the user provided a year as a command-line argument
    if len(sys.argv) != 2:
        print("Usage: python your_script_name.py <year>")
        print("Example: python your_script_name.py 2023")
        sys.exit(1)

    try:
        # Convert the command-line argument to an integer
        year_to_analyze = int(sys.argv[1])
        sort_and_print_orgs_by_project_count(year_to_analyze)
    except ValueError:
        print("Error: The year provided must be a valid number.")
        sys.exit(1)

if __name__ == "__main__":
    main()
