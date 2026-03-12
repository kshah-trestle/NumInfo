#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🔍 NumInfo - Advanced Phone Number Intelligence Tool
Modified to include Trestle API for Real-Time Liveness & Line Type Fidelity
"""

import argparse
import json
import os
import requests
import phonenumbers
from phonenumbers import geocoder, carrier, timezone
from urllib.parse import quote

# ANSI Colors for terminal output
G = '\033[92m'  # Green
Y = '\033[93m'  # Yellow
R = '\033[91m'  # Red
C = '\033[96m'  # Cyan
W = '\033[0m'   # Reset

def print_banner():
    print(f"""{C}
  _   _                 ___        __     
 | \\ | |_   _ _ __ ___ |_ _|_ __  / _| ___ 
 |  \\| | | | | '_ ` _ \\ | || '_ \\| |_ / _ \\
 | |\\  | |_| | | | | | || || | | |  _| (_) |
 |_| \\_|\\__,_|_| |_| |_|___|_| |_|_|  \\___/ 
                                            
 🔍 Advanced Phone Number Intelligence Tool
{W}""")

def get_offline_info(parsed_number):
    """Offline phone number parsing and static details"""
    return {
        "valid": phonenumbers.is_valid_number(parsed_number),
        "formatted": phonenumbers.format_number(parsed_number, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
        "country": geocoder.description_for_number(parsed_number, "en"),
        "carrier": carrier.name_for_number(parsed_number, "en"),
        "timezones": list(timezone.time_zones_for_number(parsed_number))
    }

def fetch_trestle(phone_number):
    """Trestle API for Real-Time Activity Score and VoIP Detection"""
    api_key = os.getenv("TRESTLE_API_KEY")
    if not api_key:
        return {"error": "TRESTLE_API_KEY not found in environment variables."}
    
    try:
        encoded_number = quote(phone_number)
        url = f"https://api.trestleiq.com/3.0/phone_intel?phone={encoded_number}"
        headers = {
            "x-api-key": api_key,
            "Accept": "application/json"
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            is_valid = data.get("is_valid", False)
            raw_score = data.get("activity_score")
            line_type = data.get("line_type", "Unknown")
            crr = data.get("carrier", "Unknown")

            if not is_valid:
                return {
                    "network_status": "INVALID NUMBER",
                    "activity_score": "N/A",
                    "line_type": line_type,
                    "carrier": crr
                }
            else:
                activity_score = int(raw_score) if raw_score is not None else 0
                status = "REACHABLE" if activity_score >= 70 else "INACTIVE/DISCONNECTED"
                
                return {
                    "network_status": status,
                    "activity_score": f"{activity_score}/100",
                    "line_type": line_type,
                    "carrier": crr
                }
        return {"error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}

def fetch_numverify(phone_number):
    """NumVerify API integration"""
    api_key = os.getenv("NUMVERIFY_API_KEY")
    if not api_key:
        return {"error": "NUMVERIFY_API_KEY not found in environment variables."}
    
    try:
        number = phone_number.replace("+", "")
        url = f"http://apilayer.net/api/validate?access_key={api_key}&number={number}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
        return {"error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}

def fetch_abstractapi(phone_number):
    """AbstractAPI integration"""
    api_key = os.getenv("ABSTRACT_API_KEY")
    if not api_key:
        return {"error": "ABSTRACT_API_KEY not found in environment variables."}
    
    try:
        url = f"https://phonevalidation.abstractapi.com/v1/?api_key={api_key}&phone={phone_number}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
        return {"error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}

def main():
    print_banner()
    parser = argparse.ArgumentParser(description="NumInfo - Advanced Phone Number Intelligence Tool")
    parser.add_argument("phone_number", help="Phone number to investigate (include country code)")
    parser.add_argument("-o", "--output", help="Output file name (JSON format)", default=None)
    args = parser.parse_args()

    results = {"target": args.phone_number}

    print(f"{C}[*] Analyzing: {args.phone_number}{W}\n")

    # 1. Offline Validation
    try:
        parsed = phonenumbers.parse(args.phone_number, None)
        offline_data = get_offline_info(parsed)
        results["offline_analysis"] = offline_data
        
        print(f"{G}[+] Offline Validation:{W}")
        print(f"  - Valid: {offline_data['valid']}")
        print(f"  - Formatted: {offline_data['formatted']}")
        print(f"  - Country: {offline_data['country']}")
        print(f"  - Carrier: {offline_data['carrier']}")
        print(f"  - Timezones: {', '.join(offline_data['timezones'])}\n")
    except Exception as e:
        print(f"{R}[-] Offline Validation Error: {e}{W}\n")
        results["offline_analysis"] = {"error": str(e)}

    # 2. Trestle API (Real-Time Liveness)
    print(f"{C}[*] Querying Trestle API (Liveness & VoIP Fidelity)...{W}")
    trestle_data = fetch_trestle(args.phone_number)
    results["trestle_api"] = trestle_data
    if "error" not in trestle_data:
        print(f"{G}[+] Trestle Results:{W}")
        print(f"  - Status: {trestle_data['network_status']}")
        print(f"  - Activity Score: {trestle_data['activity_score']}")
        print(f"  - Line Type: {trestle_data['line_type']}")
        print(f"  - Carrier: {trestle_data['carrier']}\n")
    else:
        print(f"{Y}[!] Trestle Skipped: {trestle_data['error']}{W}\n")

    # 3. NumVerify API
    print(f"{C}[*] Querying NumVerify API...{W}")
    nv_data = fetch_numverify(args.phone_number)
    results["numverify_api"] = nv_data
    if "error" not in nv_data:
        print(f"{G}[+] NumVerify Results:{W}")
        print(f"  - Valid: {nv_data.get('valid')}")
        print(f"  - Location: {nv_data.get('location')}")
        print(f"  - Line Type: {nv_data.get('line_type')}\n")
    else:
        print(f"{Y}[!] NumVerify Skipped: {nv_data['error']}{W}\n")

    # 4. AbstractAPI
    print(f"{C}[*] Querying AbstractAPI...{W}")
    ab_data = fetch_abstractapi(args.phone_number)
    results["abstractapi"] = ab_data
    if "error" not in ab_data:
        print(f"{G}[+] AbstractAPI Results:{W}")
        print(f"  - Valid: {ab_data.get('valid')}")
        print(f"  - Type: {ab_data.get('type')}")
        print(f"  - Location: {ab_data.get('location')}\n")
    else:
        print(f"{Y}[!] AbstractAPI Skipped: {ab_data['error']}{W}\n")

    # Output to JSON
    if args.output:
        try:
            with open(args.output, 'w') as f:
                json.dump(results, f, indent=4)
            print(f"{G}[+] Results successfully saved to {args.output}{W}")
        except Exception as e:
            print(f"{R}[-] Error saving to JSON: {e}{W}")

if __name__ == "__main__":
    main()
