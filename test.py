import requests
import json

def get_gsoc_org_data(year):
    """
    Fetches GSoC organization data for a specific year.

    Args:
        year (int): The year for which to fetch the data.

    Returns:
        list: A list of dictionaries, where each dictionary represents an organization.
        Returns None if the request fails or data cannot be parsed.
    """
    # The base URL for the GSoC Organizations API
    api_url = f"https://api.gsocorganizations.dev/{year}.json"
    
    
    try:
        # Send an HTTP GET request to the API endpoint
        response = requests.get(api_url)
        
        # Raise an exception for bad status codes (4xx or 5xx)
        response.raise_for_status()
        
        # Parse the JSON response into a Python list
        data = response.json()
        return data
        
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error occurred: {http_err}")
    except requests.exceptions.ConnectionError as conn_err:
        print(f"Connection error occurred: {conn_err}")
    except requests.exceptions.Timeout as timeout_err:
        print(f"Timeout error occurred: {timeout_err}")
    except requests.exceptions.RequestException as req_err:
        print(f"An unexpected error occurred: {req_err}")
    except json.JSONDecodeError:
        print("Failed to parse JSON response.")
        
    return None

def main():
    """
    Main function to fetch and display GSoC data for multiple years.
    """
    # List of years to fetch data for
    years_to_fetch = [2025]
    
    for year in years_to_fetch:
        org_data = get_gsoc_org_data(year)
        
        if org_data:
            # Pretty-print the first organization's data as an example
            if len(org_data) > 0:
                # Using json.dumps for pretty printing the dictionary
                print(json.dumps(org_data, indent=4))
            else:
                print("No organizations found for this year.")
        else:
            print(f"\nCould not retrieve data for {year}.")

if __name__ == "__main__":
    main()
