from typing import Dict
import numpy as np
import pandas as pd


class SignalEngine:
    def generate(self, data_map: Dict[str, pd.DataFrame]) -> Dict[str, pd.Series]:
        result = {}
        for code, df in data_map.items():
            close = df["close"]
            delta = close.diff()
            gain = delta.clip(lower=0)
            loss = -delta.clip(upper=0)
            avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
            avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
            rs = avg_gain / avg_loss.replace(0, np.nan)
            rsi = 100 - (100 / (1 + rs))
            rsi = rsi.fillna(50)

            signal = pd.Series(0.0, index=df.index)
            in_position = False
            entry_price = None
            for i in range(len(df)):
                price = close.iloc[i]
                if not in_position:
                    if rsi.iloc[i] < 30:
                        in_position = True
                        entry_price = price
                        signal.iloc[i] = 1.0
                    else:
                        signal.iloc[i] = 0.0
                else:
                    if price >= entry_price * 1.15:
                        in_position = False
                        entry_price = None
                        signal.iloc[i] = 0.0
                    else:
                        signal.iloc[i] = 1.0
            result[code] = signal
        return result
