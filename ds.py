import pandas as pd
import matplotlib.pyplot as plt

def load_stock_data(file_path):

    df = pd.read_csv(file_path)
    df.columns = df.columns.str.strip().str.lower()
    df["date"] = pd.to_datetime(df["date"], utc=True)
    df = df.sort_values(by="date")
    df["ma20"] = df["close"].rolling(window=20).mean()
    df["ma50"] = df["close"].rolling(window=50).mean()

    return df

aapl_file = r"F:\ds project\AAPL_historical_data.csv"
googl_file = r"F:\ds project\GOOGL.csv"
msft_file = r"F:\ds project\MSFT_1986-03-13_2025-04-06.csv"
aapl = load_stock_data(aapl_file)
googl = load_stock_data(googl_file)
msft = load_stock_data(msft_file)
plt.figure(figsize=(14, 7))

plt.plot(aapl["date"], aapl["close"], label="AAPL")
plt.plot(googl["date"], googl["close"], label="GOOGL")
plt.plot(msft["date"], msft["close"], label="MSFT")

plt.title("Stock Price Comparison")
plt.xlabel("Date")
plt.ylabel("Price")
plt.legend()
plt.grid(True)

plt.show()

plt.figure(figsize=(14, 7))

plt.plot(aapl["date"], aapl["ma20"], label="AAPL MA20")
plt.plot(googl["date"], googl["ma20"], label="GOOGL MA20")
plt.plot(msft["date"], msft["ma20"], label="MSFT MA20")

plt.plot(aapl["date"], aapl["ma50"], linestyle="--", label="AAPL MA50")
plt.plot(googl["date"], googl["ma50"], linestyle="--", label="GOOGL MA50")
plt.plot(msft["date"], msft["ma50"], linestyle="--", label="MSFT MA50")

plt.title("Moving Averages Comparison")
plt.xlabel("Date")
plt.ylabel("Price")
plt.legend()
plt.grid(True)

plt.show()