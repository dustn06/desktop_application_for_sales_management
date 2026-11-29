"""Tkinter desktop user interface."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from .database import StoreDB

BG = "#f3f6fb"
BLUE = "#1769aa"


def money(value: int) -> str:
    return f"{value:,.0f} đ"


class SalesApp:
    def __init__(self):
        self.db = StoreDB()
        self.root = tk.Tk()
        self.root.title("Quản lý bán hàng | Store POS")
        self.root.geometry("1180x760")
        self.root.minsize(900, 600)
        self.root.configure(bg=BG)
        self.cart: dict[int, dict] = {}
        self._style()
        self._build()
        self.refresh_all()
        self.root.bind("<Control-n>", lambda _e: self.new_sale())
        self.root.bind("<Control-f>", lambda _e: self.search_entry.focus_set())
        self.root.bind("<Control-p>", lambda _e: self.checkout())

    def _style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Treeview", rowheight=29, background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("TNotebook", background=BG)
        style.configure("TNotebook.Tab", padding=(16, 9), font=("Segoe UI", 10))
        style.configure("Primary.TButton", background=BLUE, foreground="white", padding=8)

    def _build(self):
        header = tk.Frame(self.root, bg="white", height=58)
        header.pack(fill="x")
        tk.Label(header, text="  STORE POS", bg="white", fg=BLUE, font=("Segoe UI", 16, "bold")).pack(side="left", padx=12, pady=12)
        tk.Label(header, text="Quản lý bán hàng offline", bg="white", fg="#667085", font=("Segoe UI", 10)).pack(side="left")
        tk.Label(header, text="Nhân viên: Quản lý", bg="white", fg="#344054").pack(side="right", padx=20)
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=14, pady=14)
        self.dashboard = ttk.Frame(self.tabs, padding=16)
        self.pos = ttk.Frame(self.tabs, padding=12)
        self.product_tab = ttk.Frame(self.tabs, padding=12)
        self.orders_tab = ttk.Frame(self.tabs, padding=12)
        self.customer_tab = ttk.Frame(self.tabs, padding=12)
        self.report_tab = ttk.Frame(self.tabs, padding=12)
        for page, title in [(self.dashboard,"Tổng quan"),(self.pos,"Bán hàng (POS)"),(self.product_tab,"Sản phẩm & Kho"),(self.orders_tab,"Đơn hàng"),(self.customer_tab,"Khách hàng"),(self.report_tab,"Báo cáo"),(ttk.Frame(self.tabs,padding=20),"Cài đặt")]:
            self.tabs.add(page, text=title)
        self._build_dashboard()
        self._build_pos()
        self._build_products()
        self._build_orders()
        self._build_customers()
        self._build_report()

    def _build_dashboard(self):
        ttk.Label(self.dashboard, text="Tổng quan hôm nay", font=("Segoe UI", 20, "bold")).pack(anchor="w", pady=(0, 14))
        self.stats = tk.Frame(self.dashboard, bg=BG)
        self.stats.pack(fill="x")
        self.stat_labels = {}
        for key, title in [("revenue","Doanh thu"),("orders","Đơn hàng"),("profit","Lợi nhuận gộp"),("low_stock","Sắp hết hàng")]:
            card = tk.Frame(self.stats, bg="white", padx=20, pady=16)
            card.pack(side="left", fill="x", expand=True, padx=(0, 10))
            tk.Label(card, text=title, bg="white", fg="#667085").pack(anchor="w")
            label = tk.Label(card, text="—", bg="white", fg=BLUE, font=("Segoe UI", 18, "bold"))
            label.pack(anchor="w", pady=(8, 0))
            self.stat_labels[key] = label
        ttk.Label(self.dashboard, text="Sản phẩm bán chạy hôm nay", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(24, 8))
        self.top_tree = self._tree(self.dashboard, [("name","Sản phẩm",350),("qty","Số lượng bán",160)])

    def _build_pos(self):
        left = ttk.Frame(self.pos)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        right = ttk.Frame(self.pos, width=370)
        right.pack(side="right", fill="y")
        ttk.Label(left, text="Bán hàng", font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(0, 8))
        bar = ttk.Frame(left)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text="Tìm tên / SKU / quét mã vạch:").pack(side="left")
        self.search_entry = ttk.Entry(bar)
        self.search_entry.pack(side="left", fill="x", expand=True, padx=8)
        self.search_entry.bind("<KeyRelease>", lambda _e: self.refresh_pos_products())
        self.pos_products = self._tree(left, [("sku","SKU",100),("name","Sản phẩm",260),("price","Giá bán",120),("stock","Tồn",70)])
        self.pos_products.bind("<Double-1>", self.add_selected_to_cart)
        ttk.Label(left, text="Nhấp đúp sản phẩm để thêm vào giỏ", foreground="#667085").pack(anchor="w", pady=5)
        ttk.Label(right, text="Giỏ hàng", font=("Segoe UI", 17, "bold")).pack(anchor="w", pady=(2, 10))
        self.cart_tree = self._tree(right, [("name","Mặt hàng",180),("qty","SL",45),("total","Thành tiền",110)])
        actions = ttk.Frame(right); actions.pack(fill="x", pady=7)
        ttk.Button(actions, text="− Giảm", command=lambda: self.change_cart_qty(-1)).pack(side="left")
        ttk.Button(actions, text="+ Tăng", command=lambda: self.change_cart_qty(1)).pack(side="left", padx=5)
        ttk.Button(actions, text="Xóa dòng", command=self.remove_cart_item).pack(side="right")
        ttk.Label(right, text="Khách hàng (tên hoặc SĐT, tùy chọn)").pack(anchor="w", pady=(14,3))
        self.customer_entry = ttk.Entry(right); self.customer_entry.pack(fill="x")
        ttk.Label(right, text="Giảm giá (VNĐ)").pack(anchor="w", pady=(10,3))
        self.discount_entry = ttk.Entry(right); self.discount_entry.insert(0,"0"); self.discount_entry.pack(fill="x")
        self.total_label = ttk.Label(right, text="Tổng: 0 đ", font=("Segoe UI", 18, "bold"), foreground=BLUE)
        self.total_label.pack(anchor="w", pady=14)
        ttk.Button(right, text="Thanh toán  (Ctrl+P)", style="Primary.TButton", command=self.checkout).pack(fill="x", ipady=8)
        ttk.Button(right, text="Đơn mới  (Ctrl+N)", command=self.new_sale).pack(fill="x", pady=7)

    def _build_products(self):
        row = ttk.Frame(self.product_tab); row.pack(fill="x", pady=(0,10))
        ttk.Label(row, text="Sản phẩm & Kho", font=("Segoe UI", 18, "bold")).pack(side="left")
        ttk.Button(row, text="+ Thêm sản phẩm", command=self.product_dialog).pack(side="right")
        self.product_search = ttk.Entry(row, width=30); self.product_search.pack(side="right", padx=8)
        self.product_search.bind("<KeyRelease>", lambda _e: self.refresh_products())
        self.products_tree = self._tree(self.product_tab, [("sku","SKU",100),("barcode","Mã vạch",120),("name","Tên sản phẩm",260),("category","Danh mục",130),("cost","Giá nhập",110),("price","Giá bán",110),("stock","Tồn kho",80)])
        actions=ttk.Frame(self.product_tab); actions.pack(fill="x",pady=8)
        ttk.Button(actions,text="Sửa sản phẩm",command=self.edit_product).pack(side="left")
        ttk.Button(actions,text="Ngừng kinh doanh",command=self.delete_product).pack(side="left",padx=8)

    def _build_orders(self):
        ttk.Label(self.orders_tab, text="Lịch sử đơn hàng", font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(0,10))
        self.orders_tree=self._tree(self.orders_tab,[("id","Mã đơn",90),("created","Thời gian",190),("customer","Khách hàng",220),("subtotal","Tạm tính",130),("discount","Giảm giá",120),("total","Tổng thanh toán",150)])

    def _build_customers(self):
        row=ttk.Frame(self.customer_tab); row.pack(fill="x",pady=(0,10))
        ttk.Label(row,text="Khách hàng",font=("Segoe UI",18,"bold")).pack(side="left")
        ttk.Button(row,text="+ Thêm khách hàng",command=self.customer_dialog).pack(side="right")
        self.customers_tree=self._tree(self.customer_tab,[("id","Mã",70),("name","Tên khách hàng",250),("phone","Điện thoại",180),("email","Email",250),("debt","Công nợ",120)])

    def _build_report(self):
        ttk.Label(self.report_tab,text="Báo cáo doanh thu",font=("Segoe UI",18,"bold")).pack(anchor="w",pady=(0,10))
        ttk.Label(self.report_tab,text="Tổng hợp theo ngày hiện tại; lợi nhuận là lợi nhuận gộp theo giá vốn lưu tại thời điểm bán.",foreground="#667085").pack(anchor="w")
        self.report_text=ttk.Label(self.report_tab,text="",font=("Segoe UI",14),justify="left")
        self.report_text.pack(anchor="w",pady=20)

    def _tree(self, parent, columns):
        tree=ttk.Treeview(parent,columns=[c[0] for c in columns],show="headings",selectmode="browse")
        for key,title,width in columns:
            tree.heading(key,text=title); tree.column(key,width=width,anchor="w")
        tree.pack(fill="both",expand=True)
        return tree

    def refresh_all(self):
        summary=self.db.summary()
        for key in ("revenue","orders","profit","low_stock"):
            value=money(summary[key]) if key in ("revenue","profit") else str(summary[key])
            self.stat_labels[key].configure(text=value)
        self._fill(self.top_tree,[(r["name"],r["quantity"]) for r in self.db.top_products()],("name","qty"))
        self.refresh_products(); self.refresh_pos_products(); self.refresh_orders(); self.refresh_customers()
        self.report_text.configure(text=f"Doanh thu hôm nay: {money(summary['revenue'])}\nĐơn hàng: {summary['orders']}\nLợi nhuận gộp: {money(summary['profit'])}\nSản phẩm sắp hết: {summary['low_stock']}")

    def _fill(self, tree, rows, columns):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=row)

    def refresh_products(self):
        rows=self.db.products(getattr(self,"product_search",tk.StringVar()).get() if hasattr(self,"product_search") else "")
        self._fill(self.products_tree,[(p["sku"],p["barcode"],p["name"],p["category"],money(p["cost_price"]),money(p["sale_price"]),p["stock"]) for p in rows],())
        self._product_map={p["sku"]:p for p in rows}

    def refresh_pos_products(self):
        query=self.search_entry.get() if hasattr(self,"search_entry") else ""
        rows=self.db.products(query)
        self._fill(self.pos_products,[(p["sku"],p["name"],money(p["sale_price"]),p["stock"]) for p in rows],())
        self._pos_map={p["sku"]:p for p in rows}

    def refresh_orders(self):
        rows=self.db.orders()
        self._fill(self.orders_tree,[(r["id"],r["created_at"],r["customer_name"] or "Khách lẻ",money(r["subtotal"]),money(r["discount"]),money(r["total"])) for r in rows],())

    def refresh_customers(self):
        self._fill(self.customers_tree,[(c["id"],c["name"],c["phone"],c["email"],money(c["debt"])) for c in self.db.customers()],())

    def add_selected_to_cart(self, _event=None):
        selection=self.pos_products.selection()
        if not selection: return
        sku=self.pos_products.item(selection[0],"values")[0]; product=self._pos_map[sku]
        line=self.cart.setdefault(product["id"],{"product":product,"quantity":0})
        line["quantity"]+=1
        self.refresh_cart()

    def refresh_cart(self):
        rows=[]; total=0
        for line in self.cart.values():
            p=line["product"]; qty=line["quantity"]; amount=p["sale_price"]*qty; total+=amount
            rows.append((p["name"],qty,money(amount)))
        self._fill(self.cart_tree,rows,())
        try: discount=int(self.discount_entry.get() or 0)
        except ValueError: discount=0
        self.total_label.configure(text=f"Tổng: {money(max(0,total-discount))}")

    def _selected_cart_id(self):
        selection=self.cart_tree.selection()
        if not selection:return None
        index=self.cart_tree.index(selection[0]); return list(self.cart.keys())[index]

    def change_cart_qty(self, delta):
        pid=self._selected_cart_id()
        if pid is None:return
        self.cart[pid]["quantity"]+=delta
        if self.cart[pid]["quantity"]<=0: del self.cart[pid]
        self.refresh_cart()

    def remove_cart_item(self):
        pid=self._selected_cart_id()
        if pid is not None: del self.cart[pid]; self.refresh_cart()

    def new_sale(self):
        self.cart.clear(); self.customer_entry.delete(0,"end"); self.discount_entry.delete(0,"end"); self.discount_entry.insert(0,"0"); self.refresh_cart()
        self.tabs.select(self.pos)

    def checkout(self):
        if not self.cart:
            messagebox.showwarning("Giỏ hàng trống","Hãy thêm sản phẩm trước khi thanh toán."); return
        try:
            discount=int(self.discount_entry.get() or 0)
            customer_id=None; query=self.customer_entry.get().strip()
            if query:
                found=next((c for c in self.db.customers() if query.lower() in c["name"].lower() or query==c["phone"]),None)
                if not found: raise ValueError("Không tìm thấy khách hàng. Hãy thêm khách hàng trước.")
                customer_id=found["id"]
            order_id=self.db.checkout([{"product_id":pid,"quantity":line["quantity"]} for pid,line in self.cart.items()],discount,customer_id)
        except (ValueError, Exception) as exc:
            messagebox.showerror("Không thể thanh toán",str(exc)); return
        messagebox.showinfo("Thanh toán thành công",f"Đã tạo đơn hàng #{order_id}.")
        self.new_sale(); self.refresh_all()

    def _selected_product(self):
        selection=self.products_tree.selection()
        if not selection:return None
        sku=self.products_tree.item(selection[0],"values")[0]
        return self._product_map.get(sku)

    def product_dialog(self, product=None):
        win=tk.Toplevel(self.root); win.title("Sản phẩm"); win.transient(self.root); win.grab_set()
        fields=[("SKU","sku"),("Mã vạch","barcode"),("Tên sản phẩm","name"),("Danh mục","category"),("Giá nhập (VNĐ)","cost_price"),("Giá bán (VNĐ)","sale_price"),("Số lượng tồn","stock"),("Ngưỡng cảnh báo","low_stock")]
        entries={}
        for i,(label,key) in enumerate(fields):
            ttk.Label(win,text=label).grid(row=i,column=0,sticky="w",padx=12,pady=5)
            entry=ttk.Entry(win,width=32); entry.grid(row=i,column=1,padx=12,pady=5); entries[key]=entry
            if product: entry.insert(0,str(product.get(key,"")))
        def save():
            try:
                self.db.save_product(product["id"] if product else None,entries["sku"].get(),entries["barcode"].get(),entries["name"].get(),entries["category"].get(),int(entries["cost_price"].get() or 0),int(entries["sale_price"].get() or 0),int(entries["stock"].get() or 0),int(entries["low_stock"].get() or 5))
            except Exception as exc: messagebox.showerror("Lỗi dữ liệu",str(exc),parent=win); return
            win.destroy(); self.refresh_all()
        ttk.Button(win,text="Lưu",command=save).grid(row=len(fields),column=1,sticky="e",padx=12,pady=12)

    def edit_product(self):
        product=self._selected_product()
        if product:self.product_dialog(product)

    def delete_product(self):
        product=self._selected_product()
        if product and messagebox.askyesno("Xác nhận",f"Ngừng kinh doanh sản phẩm {product['name']}?"):
            self.db.delete_product(product["id"]); self.refresh_all()

    def customer_dialog(self):
        name=simpledialog.askstring("Thêm khách hàng","Tên khách hàng:",parent=self.root)
        if not name:return
        phone=simpledialog.askstring("Thêm khách hàng","Số điện thoại:",parent=self.root) or ""
        try:self.db.add_customer(name,phone)
        except Exception as exc:messagebox.showerror("Lỗi",str(exc));return
        self.refresh_customers()

    def run(self):
        self.root.mainloop()
