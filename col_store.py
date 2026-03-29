#!/usr/bin/env python3
"""Column store — columnar storage with compression."""
import sys

class ColumnStore:
    def __init__(self):
        self.columns = {}
        self.row_count = 0
    def create_table(self, name, schema):
        for col in schema:
            self.columns[f"{name}.{col}"] = []
    def insert(self, table, row):
        for col, val in row.items():
            self.columns[f"{table}.{col}"].append(val)
        self.row_count += 1
    def scan(self, table, cols, predicate=None):
        n = len(self.columns[f"{table}.{cols[0]}"])
        mask = list(range(n))
        if predicate:
            col_data = self.columns[f"{table}.{predicate[0]}"]
            op, val = predicate[1], predicate[2]
            ops = {"=": lambda a,b: a==b, ">": lambda a,b: a>b, "<": lambda a,b: a<b}
            mask = [i for i in mask if ops[op](col_data[i], val)]
        result = {c: [self.columns[f"{table}.{c}"][i] for i in mask] for c in cols}
        return result, len(mask)
    def aggregate(self, table, col, fn="sum", group_by=None):
        data = self.columns[f"{table}.{col}"]
        if group_by:
            groups = {}
            gdata = self.columns[f"{table}.{group_by}"]
            for g, v in zip(gdata, data):
                groups.setdefault(g, []).append(v)
            fns = {"sum": sum, "avg": lambda x: sum(x)/len(x), "count": len, "min": min, "max": max}
            return {k: fns[fn](v) for k, v in sorted(groups.items())}
        fns = {"sum": sum, "avg": lambda x: sum(x)/len(x), "count": len}
        return fns[fn](data)

    @staticmethod
    def rle_compress(data):
        if not data: return []
        result = []; curr = data[0]; count = 1
        for v in data[1:]:
            if v == curr: count += 1
            else: result.append((curr, count)); curr = v; count = 1
        result.append((curr, count))
        return result

if __name__ == "__main__":
    cs = ColumnStore()
    cs.create_table("sales", ["region", "product", "amount"])
    import random
    for _ in range(1000):
        cs.insert("sales", {"region": random.choice(["East","West","North","South"]),
                            "product": random.choice(["A","B","C"]),
                            "amount": random.randint(10, 500)})
    result, count = cs.scan("sales", ["region", "amount"], ("region", "=", "East"))
    print(f"East region: {count} rows, total=${sum(result['amount'])}")
    print(f"\nSum by region: {cs.aggregate('sales', 'amount', 'sum', 'region')}")
    print(f"Avg by product: {cs.aggregate('sales', 'amount', 'avg', 'product')}")
    rle = cs.rle_compress(sorted(cs.columns["sales.region"]))
    print(f"\nRLE compression: {len(cs.columns['sales.region'])} -> {len(rle)} runs")
