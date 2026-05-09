
from dotenv import load_dotenv
import requests
import os
import json
from datetime import datetime
import pandas as pd

load_dotenv()

def clearScreen():
    os.system("cls" if os.name == "nt" else "clear")

def priceApi():
    API_KEY = os.getenv('API_KEY')
    BASE_URL = "https://api.metalpriceapi.com/v1/latest"

    params = {
        'api_key': API_KEY,
        'base': 'USD',
        'currencies': 'XAU,XAG'
    }

    try:
        response = requests.get(BASE_URL, params=params)

        if response.status_code == 200:
            data = response.json()
            rates = data.get('rates',{})
            gold_price_per_oz = 1 / rates.get('XAU',0)
            silver_price_per_oz = 1 / rates.get('XAG', 0)

            return gold_price_per_oz, silver_price_per_oz

        else:
            print(f"Error: API request failed with status code {response.status_code}")
            print(response.text)

    except requests.exceptions.RequestException as e:
        print(f"Network error ocurred: {e}")
        return None

def jsonOrApi():

    folder = "Automate" #folder name
    os.makedirs(folder,exist_ok=True) #if the folder exists nothing happens, if it doesnt exist it creates it
    path = os.path.join(folder,"prices.json") # it combines everything together to send it to that direction

    now = datetime.now()
    date = now.strftime("%d/%m/%Y")

    try:

        with open(path,"r") as file:
            data = json.load(file)
        dateJson = data["date"]
        goldJson = data["gold"]
        silverJson = data["silver"]

        if dateJson == date:
            return goldJson,silverJson
        
        else:
            result = priceApi()          # ← call first
            if result is None:           # ← guard
                return None
            goldPrice, silverPrice = result
            datePrices = {"date":date,"gold":goldPrice,"silver":silverPrice}
            with open(path,"w") as file:
                json.dump(datePrices,file,indent=2)
            return goldPrice,silverPrice
    except FileNotFoundError:
            result = priceApi()          # ← call first
            if result is None:           # ← guard
                return None
            goldPrice, silverPrice = result
            datePrices = {"date":date,"gold":goldPrice,"silver":silverPrice}
            with open(path,"w") as file:
                json.dump(datePrices,file,indent=2)
            return goldPrice,silverPrice

def loadExcel():
    folder = "Automate"
    os.makedirs(folder,exist_ok=True)
    path = os.path.join(folder,"inventory.xlsx")
    file = pd.ExcelFile(path)
    metal = file.parse("metal")
    stone = file.parse("stone")
    extra = file.parse("extra")

    return path,metal,stone,extra
    

class Pricing:
    def __init__(self, metalrow, metalPrice,stoneSheet,extraRows):
        self.metalPrice = metalPrice
        self.metalrow = metalrow
        self.stoneSheet = stoneSheet
        self.extraRows = extraRows
        self.inventory = {}
    #works 
    def stones(self):
        filtered = self.stoneSheet[self.stoneSheet["piece_id"] == self.metalrow["piece_id"]]

        for _, stoneRow in filtered.iterrows():
            stoneName = stoneRow["stone_name"]
            self.inventory[stoneName] = {"carat":stoneRow["carat"],"amount":stoneRow["qty"],"pricePerStone":stoneRow["price_per_stone"]}

        totalCostStones = 0.0
        for stone,detail in self.inventory.items():
            stoneMulti = float(detail["amount"] * detail["pricePerStone"])
            totalCostStones += stoneMulti
        return totalCostStones

    def weightPrice(self):
        if self.metalrow["metal"] == "gold":
            purity = self.metalrow["purity"]
            totalPurity = self.metalrow["weight_g"] * (purity/24)
        elif self.metalrow["metal"] == "silver":
            totalPurity = self.metalrow["weight_g"] * (0.925)
        else:
            print(f"Unkown metal: {self.metalrow["metal"]}")
            return 0
        priceTotalGrams = (totalPurity * self.metalPrice) / 31.1035
        return priceTotalGrams

        
#works
    def jobWage(self):
        fullprice = self.metalrow["labor_hours"] * self.metalrow["hourly_rate"]
        return fullprice
#works
    def extraCosts(self):
        if self.extraRows.empty:
            return 0
        return self.extraRows["cost"].sum()

    def totalPricing(self):
        stoneresult = self.stones()
        jobpricing = self.jobWage()
        extraTotal = self.extraCosts()
        totalmetal = self.weightPrice()
        fullTotal = stoneresult + jobpricing + extraTotal + totalmetal
        print(f"{fullTotal}")
        return fullTotal
def main():

    print("Pricing calculator")
    prices = jsonOrApi()
    if prices is None:
        return
    goldPrice, silverPrice = prices
    path, metal, stone, extra = loadExcel()

    print(f"Latest metal prices (per troy ounce): ")
    print(f"Gold: ${goldPrice:,.2f} USD")
    print(f"Silver: ${silverPrice:,.2f} USD")

    results = []  # collect all rows here

    for _, row in metal.iterrows():
        piece_id = row["piece_id"]
        
        extraRows = extra[extra["piece_id"] == piece_id]

        if row["metal"] == "gold":
            print(f"\n{row['piece_name']} - Gold piece")
            pricing = Pricing(row, goldPrice, stone, extraRows)
        elif row["metal"] == "silver":
            print(f"\n{row['piece_name']} - Silver piece")
            pricing = Pricing(row, silverPrice, stone, extraRows)

        total = pricing.totalPricing()
        results.append({
            "piece_id": row["piece_id"],
            "piece_name": row["piece_name"],
            "TotalPrice": round(total, 2)
        })

    # Write all results at once
    summary = pd.DataFrame(results)
    with pd.ExcelWriter(path, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
        summary.to_excel(writer, sheet_name="total", index=False)

    print("\n--- Final Summary ---")
    print(summary.to_string(index=False))

    

main()