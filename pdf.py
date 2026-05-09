from dotenv import load_dotenv
import requests
import os
import json
from datetime import datetime
import pandas as pd
from fpdf import FPDF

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
    def __init__(self, metalrow, metalPrice, stoneSheet, extraRows):
        self.metalPrice = metalPrice
        self.metalrow = metalrow
        self.stoneSheet = stoneSheet
        self.extraRows = extraRows
        self.inventory = {}
        self.stones_data = []  # Store stones data for PDF table
        self.extra_data = []   # Store extra costs data for PDF table
    
    #works 
    def stones(self):
        filtered = self.stoneSheet[self.stoneSheet["piece_id"] == self.metalrow["piece_id"]]
        self.stones_data = []  # Reset for this piece
        totalCostStones = 0.0
        
        for _, stoneRow in filtered.iterrows():
            stoneName = stoneRow["stone_name"]
            carat = stoneRow["carat"]
            qty = stoneRow["qty"]
            pricePerStone = stoneRow["price_per_stone"]
            stoneTotal = qty * pricePerStone
            
            # Store for PDF table
            self.stones_data.append({
                "stone_name": stoneName,
                "carat": carat,
                "quantity": qty,
                "price_per_stone": pricePerStone,
                "total": stoneTotal
            })
            
            self.inventory[stoneName] = {"carat": carat, "amount": qty, "pricePerStone": pricePerStone}
            totalCostStones += stoneTotal
            
        return totalCostStones

    def weightPrice(self):
        if self.metalrow["metal"] == "gold":
            purity = self.metalrow["purity"]
            totalPurity = self.metalrow["weight_g"] * (purity/24)
        elif self.metalrow["metal"] == "silver":
            totalPurity = self.metalrow["weight_g"] * (0.925)
        else:
            print(f"Unkown metal: {self.metalrow['metal']}")
            return 0
        priceTotalGrams = (totalPurity * self.metalPrice) / 31.1035
        return priceTotalGrams

    #works
    def jobWage(self):
        fullprice = self.metalrow["labor_hours"] * self.metalrow["hourly_rate"]
        return fullprice
    
    #works
    def extraCosts(self):
        self.extra_data = []  # Reset for this piece
        if self.extraRows.empty:
            return 0
        
        totalExtra = 0
        for _, row in self.extraRows.iterrows():
            cost_name = row["name_of_cost"]
            cost = row["cost"]
            self.extra_data.append({
                "name_of_cost": cost_name,
                "cost": cost
            })
            totalExtra += cost
            
        return totalExtra

    def totalPricing(self):
        stoneresult = self.stones()
        jobpricing = self.jobWage()
        extraTotal = self.extraCosts()
        totalmetal = self.weightPrice()
        fullTotal = stoneresult + jobpricing + extraTotal + totalmetal
        return fullTotal

class PDFReport(FPDF):
    def __init__(self, gold_price, silver_price):
        super().__init__()
        self.gold_price = gold_price
        self.silver_price = silver_price
    
    def header(self):
        # Company header
        self.set_font('helvetica', style='B', size=16)
        self.set_text_color(0, 0, 128)  # Navy blue
        self.cell(0, 10, 'Jewelry Cost Analysis Report', align='C', new_x='LMARGIN', new_y='NEXT')
        self.set_font('helvetica', style='I', size=10)
        self.set_text_color(100, 100, 100)  # Gray
        self.cell(0, 5, f'Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}', align='C', new_x='LMARGIN', new_y='NEXT')
        self.ln(5)
        
        # Metal prices info
        self.set_font('helvetica', size=9)
        self.set_text_color(0, 0, 0)
        self.cell(0, 5, f'Current Metal Prices (USD/troy oz): Gold: ${self.gold_price:,.2f} | Silver: ${self.silver_price:,.2f}', 
                 align='C', new_x='LMARGIN', new_y='NEXT')
        self.ln(8)
        
        # Line separator
        self.set_draw_color(0, 0, 128)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)
    
    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', style='I', size=8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 10, f'Page {self.page_no()}', align='C')
    
    def add_piece_page(self, piece_id, piece_name, metal_type, pricing_obj, total_price):
        self.add_page()
        
        # Title for this piece
        self.set_font('helvetica', style='B', size=14)
        self.set_text_color(0, 0, 128)
        self.cell(0, 10, f'Piece ID: {piece_id} - {piece_name}', new_x='LMARGIN', new_y='NEXT')
        self.set_font('helvetica', size=11)
        self.set_text_color(0, 0, 0)
        self.cell(0, 6, f'Metal Type: {metal_type.upper()}', new_x='LMARGIN', new_y='NEXT')
        self.ln(5)
        
        # 1. Metal Information Table
        self.set_font('helvetica', style='B', size=11)
        self.set_fill_color(220, 220, 255)  # Light blue background
        self.cell(0, 8, 'Metal Cost Breakdown', fill=True, new_x='LMARGIN', new_y='NEXT')
        self.ln(2)
        
        # Metal table headers
        self.set_font('helvetica', style='B', size=9)
        self.set_fill_color(200, 200, 220)
        self.cell(40, 8, 'Metal Type', border=1, fill=True)
        self.cell(30, 8, 'Weight (g)', border=1, fill=True)
        self.cell(30, 8, 'Purity', border=1, fill=True)
        self.cell(50, 8, 'Pure Metal Weight (g)', border=1, fill=True)
        self.cell(40, 8, 'Metal Cost', border=1, fill=True, align='R')
        self.ln()
        
        # Metal table data
        self.set_font('helvetica', size=9)
        metal_row = pricing_obj.metalrow
        if metal_type == "gold":
            purity_value = f"{metal_row['purity']}k"
            pure_weight = metal_row['weight_g'] * (metal_row['purity']/24)
        else:  # silver
            purity_value = "925"
            pure_weight = metal_row['weight_g'] * 0.925
        
        metal_cost = pricing_obj.weightPrice()
        
        self.cell(40, 8, metal_type.capitalize(), border=1)
        self.cell(30, 8, f"{metal_row['weight_g']:.2f}", border=1)
        self.cell(30, 8, purity_value, border=1)
        self.cell(50, 8, f"{pure_weight:.2f}", border=1)
        self.cell(40, 8, f"${metal_cost:.2f}", border=1, align='R')
        self.ln()
        self.ln(5)
        
        # 2. Labor Information
        self.set_font('helvetica', style='B', size=11)
        self.set_fill_color(220, 220, 255)
        self.cell(0, 8, 'Labor Cost Breakdown', fill=True, new_x='LMARGIN', new_y='NEXT')
        self.ln(2)
        
        labor_cost = pricing_obj.jobWage()
        self.set_font('helvetica', size=9)
        self.cell(50, 8, 'Labor Hours:', border=0)
        self.cell(40, 8, f"{metal_row['labor_hours']:.1f}", border=1)
        self.cell(50, 8, 'Hourly Rate:', border=0)
        self.cell(40, 8, f"${metal_row['hourly_rate']:.2f}", border=1)
        self.ln()
        self.cell(50, 8, 'Total Labor Cost:', border=0)
        self.cell(130, 8, f"${labor_cost:.2f}", border=1)
        self.ln(10)
        
        # 3. Stones Information (if any)
        if pricing_obj.stones_data:
            self.set_font('helvetica', style='B', size=11)
            self.set_fill_color(220, 220, 255)
            self.cell(0, 8, 'Stones Cost Breakdown', fill=True, new_x='LMARGIN', new_y='NEXT')
            self.ln(2)
            
            # Stones table headers
            self.set_font('helvetica', style='B', size=9)
            self.set_fill_color(200, 200, 220)
            self.cell(40, 8, 'Stone Name', border=1, fill=True)
            self.cell(25, 8, 'Carat', border=1, fill=True)
            self.cell(25, 8, 'Quantity', border=1, fill=True)
            self.cell(45, 8, 'Price per Stone', border=1, fill=True)
            self.cell(45, 8, 'Total', border=1, fill=True, align='R')
            self.ln()
            
            # Stones table data
            self.set_font('helvetica', size=9)
            stones_total = 0
            for stone in pricing_obj.stones_data:
                self.cell(40, 8, stone['stone_name'], border=1)
                self.cell(25, 8, f"{stone['carat']:.1f}", border=1)
                self.cell(25, 8, str(stone['quantity']), border=1)
                self.cell(45, 8, f"${stone['price_per_stone']:.2f}", border=1)
                self.cell(45, 8, f"${stone['total']:.2f}", border=1, align='R')
                self.ln()
                stones_total += stone['total']
            
            self.set_font(style='B')
            self.cell(135, 8, 'Total Stones Cost:', border=1)
            self.cell(45, 8, f"${stones_total:.2f}", border=1, align='R')
            self.ln(10)
        
        # 4. Extra Costs (if any)
        if pricing_obj.extra_data:
            self.set_font('helvetica', style='B', size=11)
            self.set_fill_color(220, 220, 255)
            self.cell(0, 8, 'Additional Costs', fill=True, new_x='LMARGIN', new_y='NEXT')
            self.ln(2)
            
            # Extra costs table headers
            self.set_font('helvetica', style='B', size=9)
            self.set_fill_color(200, 200, 220)
            self.cell(100, 8, 'Cost Description', border=1, fill=True)
            self.cell(80, 8, 'Amount', border=1, fill=True, align='R')
            self.ln()
            
            # Extra costs table data
            self.set_font('helvetica', size=9)
            extra_total = 0
            for extra in pricing_obj.extra_data:
                self.cell(100, 8, extra['name_of_cost'], border=1)
                self.cell(80, 8, f"${extra['cost']:.2f}", border=1, align='R')
                self.ln()
                extra_total += extra['cost']
            
            self.set_font(style='B')
            self.cell(100, 8, 'Total Additional Costs:', border=1)
            self.cell(80, 8, f"${extra_total:.2f}", border=1, align='R')
            self.ln(10)
        
        # 5. Grand Total
        self.ln(5)
        self.set_draw_color(0, 0, 128)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)
        
        self.set_font('helvetica', style='B', size=14)
        self.set_text_color(0, 100, 0)  # Dark green
        self.cell(120, 10, 'GRAND TOTAL:', border=0)
        self.cell(70, 10, f'${total_price:,.2f}', border=1, align='R', fill=True)
        self.set_fill_color(220, 255, 220)
        self.ln(15)
        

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
    
    # Create PDF
    pdf = PDFReport(goldPrice, silverPrice)

    for _, row in metal.iterrows():
        piece_id = row["piece_id"]
        
        extraRows = extra[extra["piece_id"] == piece_id]

        if row["metal"] == "gold":
            print(f"\n{row['piece_name']} - Gold piece")
            pricing = Pricing(row, goldPrice, stone, extraRows)
            # metal_type = "gold"
        elif row["metal"] == "silver":
            print(f"\n{row['piece_name']} - Silver piece")
            pricing = Pricing(row, silverPrice, stone, extraRows)
            # metal_type = "silver"
        else:
            continue

        total = pricing.totalPricing()
        rounded_total = round(total, 2)
        
        # Add page to PDF for this piece
        pdf.add_piece_page(piece_id, row['piece_name'], row['metal'], pricing, rounded_total)
        
        results.append({
            "piece_id": row["piece_id"],
            "piece_name": row["piece_name"],
            "TotalPrice": rounded_total
        })

    # Save the PDF
    pdf_output_path = os.path.join("Automate", f"jewelry_cost_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")
    pdf.output(pdf_output_path)
    print(f"\n PDF report generated: {pdf_output_path}")

    # Write all results to Excel
    summary = pd.DataFrame(results)
    with pd.ExcelWriter(path, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
        summary.to_excel(writer, sheet_name="total", index=False)

    print("\n--- Final Summary ---")
    print(summary.to_string(index=False))

if __name__ == "__main__":
    main()