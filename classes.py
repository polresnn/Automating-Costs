from dotenv import load_dotenv
import requests
import os
import json
from datetime import datetime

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
            goldPrice, silverPrice = priceApi()
            datePrices = {"date":date,"gold":goldPrice,"silver":silverPrice}
            with open(path,"w") as file:
                json.dump(datePrices,file,indent=2)
            return goldPrice,silverPrice
    except FileNotFoundError:
            goldPrice, silverPrice = priceApi()
            datePrices = {"date":date,"gold":goldPrice,"silver":silverPrice}
            with open(path,"w") as file:
                json.dump(datePrices,file,indent=2)
            return goldPrice,silverPrice


class Pricing:
    def __init__(self, decision, metalPrice):
        self.decision = decision
        self.metalPrice = metalPrice
        self.inventory = {}
        self.listCosts = {}
        
    @staticmethod
    def get_yes_no(prompt):
        while True:
            answer = input(prompt).strip().lower()
            if answer in ("yes", "no"):
                return answer
            print("Please enter 'yes' or 'no'.")
#works
    def stones(self):
        decision = self.get_yes_no("Any stones in it? (yes/no): ")
        if decision == "no":
            return 0
        elif decision == "yes":
            while True:
                print("Stone section")
                stone = input("Name of the stone: ")
                Carat = input("Carat size: ")
                amount = int(input("How many: "))
                pricePerStone = float(input("Price per stone: "))
                self.inventory[stone] = {"carat":Carat,"amount":amount,"pricePerStone":pricePerStone}
                decision = self.get_yes_no("Do you want to add another stone? (yes/no): ")
                if decision == "yes":
                    continue
                elif decision == "no":
                    totalCostStones = float(0)
                    for stone,detail in self.inventory.items():
                        stoneMulti = float(detail["amount"] * detail["pricePerStone"])
                        totalCostStones += stoneMulti
                    return totalCostStones
                else:
                    print("Thats not a option")
        else:
            print("Thats not a option")

#works
    def weightPrice(self):
        print("Metal Section")
        while True:
            try:
                weightGram = float(input("Enter weight in grams: "))
                break
            except ValueError:
                print("That is not a number pls try again")
        if self.decision == "gold":
            purity = int(input("Enter number of karat(10,14,18,22,23,24): "))
            totalPurity = weightGram * (purity/24)
        elif self.decision == "silver":
            totalPurity = weightGram * (0.925)
        priceTotalGrams = (totalPurity * self.metalPrice) / 31.1035
        return priceTotalGrams

        
#works
    def jobWage(self):
        print("Wage section")
        hour = int(input("How much do you charge per hour: "))
        pieceTime = int(input("How many hours did it take to create the piece: "))
        return hour, pieceTime
#works
    def extraCosts(self):
        print("Extra costs section")
        decision = self.get_yes_no("Do you want to add any extra costs? (yes/no): ")
        if decision == "yes":
                while True:
                    costName = input("Name of the cost: ")
                    costPrice = float(input("Cost price: "))
                    self.listCosts[costName] = costPrice
                    option = self.get_yes_no("Do you wish to add more? (yes/no): ")
                    if option == "yes":
                        continue
                    elif option == "no":
                        total = float(0)
                        for value in self.listCosts.values():
                            total += value
                        return total
                    else:
                        print("Thats not a option")
                        
        elif decision == "no":
            return 0 
        else:
            print("Not a valid option")

    def totalPricing(self):
        totalWeightPrice = self.weightPrice()
        clearScreen()
        totalStonePrices = self.stones()
        clearScreen()        
        hour,pieceTime = self.jobWage()
        totalJobWage = hour * pieceTime
        clearScreen()
        totalExtraCost = self.extraCosts()
        clearScreen()
        
        print(f"\nHourly pay: {hour}\nTime that took make the piece: {pieceTime}\nTotal Job wage: {totalJobWage}\n")
        print(f"Metal Price of the piece: {totalWeightPrice:.2f}\n")
        print(f"List of stones in the piece: ")
        for stone,details in self.inventory.items():
            print(f"Stone: {stone}")
            print(f"carat: {details['carat']}\nquantity: {details['amount']}\nPrice per stone: {details['pricePerStone']}")
        print(f"Total price of the stones: {totalStonePrices}\n")

        print(f"List of extra costs: ")
        for key,value in self.listCosts.items():
            print(f"{key}: {value}")
        print(f"Total extra costs: {totalExtraCost}\n")
        total = totalWeightPrice + totalStonePrices + totalJobWage + totalExtraCost
        print(f"TOTAL PRICE: {total:.2f}")


def main():

    while True:
        print("Pricing calculator")

        goldPrice,silverPrice = jsonOrApi()

        print(f"Latest metal prices (per troy ounce): ")
        print(f"Gold: ${goldPrice:,.2f} USD")
        print(f"silver: ${silverPrice:,.2f} USD")

        decision = input("Gold or Silver or q to exit: ").lower()
        clearScreen()
        if decision == "q":
            break
        if decision == "gold":
            goldpricing = Pricing(decision,goldPrice)
            goldpricing.totalPricing()
        elif decision == "silver":
            silverPricing = Pricing(decision,silverPrice)
            silverPricing.totalPricing()
        else:
            print("Thats not a option")

main()