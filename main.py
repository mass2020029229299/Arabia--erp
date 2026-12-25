from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Numeric, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import Session
from datetime import datetime
from decimal import Decimal
from database import Base, engine, SessionLocal

app = FastAPI(title="العربية ERP", description="نظام تخطيط موارد المؤسسات", version="1.0.0")

# ---------- Database ----------
def get_db():
    if SessionLocal is None:
        raise HTTPException(503, "قاعدة البيانات غير مهيأة")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------- Tables ----------
class Company(Base):
    __tablename__ = "erp_companies"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)

class Partner(Base):
    __tablename__ = "erp_partners"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("erp_companies.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    partner_type = Column(String(20), nullable=False)
    phone = Column(String(50))

class Product(Base):
    __tablename__ = "erp_products"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("erp_companies.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    barcode = Column(String(100))
    price = Column(Numeric(18, 2), nullable=False, default=0)
    quantity = Column(Numeric(18, 3), nullable=False, default=0)

class Currency(Base):
    __tablename__ = "erp_currencies"
    id = Column(Integer, primary_key=True)
    code = Column(String(10), unique=True, nullable=False)
    name = Column(String(50), nullable=False)

class Account(Base):
    __tablename__ = "erp_accounts"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("erp_companies.id"), nullable=False, index=True)
    number = Column(String(30), nullable=False)
    name = Column(String(200), nullable=False)
    account_type = Column(String(30), nullable=False)
    __table_args__ = (UniqueConstraint("company_id", "number"),)

class JournalEntry(Base):
    __tablename__ = "erp_journal_entries"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("erp_companies.id"), nullable=False, index=True)
    entry_date = Column(DateTime, default=datetime.utcnow)
    description = Column(String(500))

class JournalLine(Base):
    __tablename__ = "erp_journal_lines"
    id = Column(Integer, primary_key=True)
    entry_id = Column(Integer, ForeignKey("erp_journal_entries.id"), nullable=False)
    account_id = Column(Integer, ForeignKey("erp_accounts.id"), nullable=False)
    debit = Column(Numeric(18, 2), nullable=False, default=0)
    credit = Column(Numeric(18, 2), nullable=False, default=0)

class SalesInvoice(Base):
    __tablename__ = "erp_sales_invoices"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("erp_companies.id"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("erp_partners.id"), nullable=False)
    invoice_date = Column(DateTime, default=datetime.utcnow)
    total = Column(Numeric(18, 2), nullable=False, default=0)

class SalesLine(Base):
    __tablename__ = "erp_sales_lines"
    id = Column(Integer, primary_key=True)
    invoice_id = Column(Integer, ForeignKey("erp_sales_invoices.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("erp_products.id"), nullable=False)
    quantity = Column(Numeric(18, 3), nullable=False)
    price = Column(Numeric(18, 2), nullable=False)

class PurchaseInvoice(Base):
    __tablename__ = "erp_purchase_invoices"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("erp_companies.id"), nullable=False, index=True)
    supplier_id = Column(Integer, ForeignKey("erp_partners.id"), nullable=False)
    invoice_date = Column(DateTime, default=datetime.utcnow)
    total = Column(Numeric(18, 2), nullable=False, default=0)

class PurchaseLine(Base):
    __tablename__ = "erp_purchase_lines"
    id = Column(Integer, primary_key=True)
    invoice_id = Column(Integer, ForeignKey("erp_purchase_invoices.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("erp_products.id"), nullable=False)
    quantity = Column(Numeric(18, 3), nullable=False)
    price = Column(Numeric(18, 2), nullable=False)

# ---------- Input models ----------
class CompanyInput(BaseModel):
    name: str

class PartnerInput(BaseModel):
    company_id: int
    name: str
    partner_type: str
    phone: str = ""

class ProductInput(BaseModel):
    company_id: int
    name: str
    barcode: str = ""
    price: Decimal = Decimal("0")

class AccountInput(BaseModel):
    company_id: int
    number: str
    name: str
    account_type: str

class LineInput(BaseModel):
    account_id: int
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")

class EntryInput(BaseModel):
    company_id: int
    description: str = ""
    lines: list[LineInput]

class InvoiceItem(BaseModel):
    product_id: int
    quantity: Decimal
    price: Decimal

class SalesInput(BaseModel):
    company_id: int
    customer_id: int
    items: list[InvoiceItem]

class PurchaseInput(BaseModel):
    company_id: int
    supplier_id: int
    items: list[InvoiceItem]

# ---------- Startup ----------
@app.on_event("startup")
def startup():
    if engine is not None:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            for code, name in [
                ("YER", "الريال اليمني"),
                ("USD", "الدولار الأمريكي"),
                ("SAR", "الريال السعودي"),
            ]:
                if not db.query(Currency).filter_by(code=code).first():
                    db.add(Currency(code=code, name=name))
            db.commit()
        finally:
            db.close()

# ---------- Basic ----------
@app.get("/")
def home():
    return {"system": "العربية ERP", "status": "running", "message": "مرحباً بك"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/database-check")
def database_check():
    if engine is None:
        return {"database": "not configured"}
    from sqlalchemy import text
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"database": "connected"}

@app.get("/api/modules")
def modules():
    return {"modules": ["لوحة التحكم", "الحسابات", "المبيعات", "المشتريات",
        "المستودعات", "العملاء", "الموردون", "العملات", "التقارير", "الإعدادات"]}

# ---------- Companies ----------
@app.post("/companies")
def add_company(data: CompanyInput, db: Session = Depends(get_db)):
    item = Company(name=data.name.strip())
    if not item.name:
        raise HTTPException(400, "اسم المؤسسة مطلوب")
    db.add(item); db.commit(); db.refresh(item)
    return {"id": item.id, "name": item.name}

@app.get("/companies")
def list_companies(db: Session = Depends(get_db)):
    return db.query(Company).order_by(Company.id).all()

# ---------- Partners ----------
@app.post("/partners")
def add_partner(data: PartnerInput, db: Session = Depends(get_db)):
    if data.partner_type not in ("customer", "supplier"):
        raise HTTPException(400, "النوع يجب أن يكون customer أو supplier")
    if not db.get(Company, data.company_id):
        raise HTTPException(404, "المؤسسة غير موجودة")
    item = Partner(**data.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@app.get("/partners")
def list_partners(company_id: int, db: Session = Depends(get_db)):
    return db.query(Partner).filter_by(company_id=company_id).order_by(Partner.id).all()

# ---------- Products ----------
@app.post("/products")
def add_product(data: ProductInput, db: Session = Depends(get_db)):
    if not db.get(Company, data.company_id):
        raise HTTPException(404, "المؤسسة غير موجودة")
    if data.price < 0:
        raise HTTPException(400, "السعر لا يمكن أن يكون سالباً")
    item = Product(**data.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@app.get("/products")
def list_products(company_id: int, db: Session = Depends(get_db)):
    return db.query(Product).filter_by(company_id=company_id).order_by(Product.id).all()

# ---------- Currencies ----------
@app.get("/currencies")
def list_currencies(db: Session = Depends(get_db)):
    return db.query(Currency).order_by(Currency.code).all()

# ---------- Accounts ----------
@app.post("/accounts")
def add_account(data: AccountInput, db: Session = Depends(get_db)):
    if not db.get(Company, data.company_id):
        raise HTTPException(404, "المؤسسة غير موجودة")
    item = Account(**data.model_dump())
    db.add(item)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(400, "رقم الحساب مستخدم أو البيانات غير صحيحة")
    db.refresh(item)
    return item

@app.get("/accounts")
def list_accounts(company_id: int, db: Session = Depends(get_db)):
    return db.query(Account).filter_by(company_id=company_id).order_by(Account.number).all()

# ---------- Balanced journal entries ----------
@app.post("/journal-entries")
def add_entry(data: EntryInput, db: Session = Depends(get_db)):
    if not db.get(Company, data.company_id):
        raise HTTPException(404, "المؤسسة غير موجودة")
    if len(data.lines) < 2:
        raise HTTPException(400, "القيد يحتاج سطرين على الأقل")
    debit = sum((x.debit for x in data.lines), Decimal("0"))
    credit = sum((x.credit for x in data.lines), Decimal("0"))
    if debit <= 0 or debit != credit:
        raise HTTPException(400, "القيد غير متوازن")
    for line in data.lines:
        if line.debit < 0 or line.credit < 0 or ((line.debit > 0) == (line.credit > 0)):
            raise HTTPException(400, "كل سطر يجب أن يكون مديناً أو دائناً فقط")
        account = db.get(Account, line.account_id)
        if not account or account.company_id != data.company_id:
            raise HTTPException(400, "الحساب غير صحيح")
    try:
        entry = JournalEntry(company_id=data.company_id, description=data.description)
        db.add(entry); db.flush()
        for line in data.lines:
            db.add(JournalLine(entry_id=entry.id, account_id=line.account_id,
                               debit=line.debit, credit=line.credit))
        db.commit()
        return {"message": "تم حفظ القيد", "entry_id": entry.id}
    except Exception:
        db.rollback()
        raise

# ---------- Sales ----------
@app.post("/sales")
def create_sale(data: SalesInput, db: Session = Depends(get_db)):
    if not data.items:
        raise HTTPException(400, "الفاتورة فارغة")
    customer = db.get(Partner, data.customer_id)
    if not customer or customer.company_id != data.company_id or customer.partner_type != "customer":
        raise HTTPException(400, "العميل غير صحيح")
    total = Decimal("0")
    prepared = []
    for row in data.items:
        if row.quantity <= 0 or row.price < 0:
            raise HTTPException(400, "الكمية أو السعر غير صحيح")
        product = db.get(Product, row.product_id)
        if not product or product.company_id != data.company_id:
            raise HTTPException(400, "الصنف غير صحيح")
        if product.quantity < row.quantity:
            raise HTTPException(400, f"المخزون غير كافٍ للصنف {product.name}")
        prepared.append((product, row))
        total += row.quantity * row.price
    try:
        invoice = SalesInvoice(company_id=data.company_id, customer_id=data.customer_id, total=total)
        db.add(invoice); db.flush()
        for product, row in prepared:
            product.quantity -= row.quantity
            db.add(SalesLine(invoice_id=invoice.id, product_id=product.id,
                             quantity=row.quantity, price=row.price))
        db.commit()
        return {"invoice_id": invoice.id, "total": str(total), "message": "تم تسجيل الفاتورة"}
    except Exception:
        db.rollback()
        raise

@app.get("/sales")
def list_sales(company_id: int, db: Session = Depends(get_db)):
    return db.query(SalesInvoice).filter_by(company_id=company_id).order_by(SalesInvoice.id.desc()).all()

# ---------- Purchases ----------
@app.post("/purchases")
def create_purchase(data: PurchaseInput, db: Session = Depends(get_db)):
    if not data.items:
        raise HTTPException(400, "الفاتورة فارغة")
    supplier = db.get(Partner, data.supplier_id)
    if not supplier or supplier.company_id != data.company_id or supplier.partner_type != "supplier":
        raise HTTPException(400, "المورد غير صحيح")
    total = Decimal("0")
    prepared = []
    for row in data.items:
        if row.quantity <= 0 or row.price < 0:
            raise HTTPException(400, "الكمية أو السعر غير صحيح")
        product = db.get(Product, row.product_id)
        if not product or product.company_id != data.company_id:
            raise HTTPException(400, "الصنف غير صحيح")
        prepared.append((product, row))
        total += row.quantity * row.price
    try:
        invoice = PurchaseInvoice(company_id=data.company_id, supplier_id=data.supplier_id, total=total)
        db.add(invoice); db.flush()
        for product, row in prepared:
            product.quantity += row.quantity
            db.add(PurchaseLine(invoice_id=invoice.id, product_id=product.id,
                                quantity=row.quantity, price=row.price))
        db.commit()
        return {"invoice_id": invoice.id, "total": str(total), "message": "تم تسجيل الفاتورة"}
    except Exception:
        db.rollback()
        raise

@app.get("/purchases")
def list_purchases(company_id: int, db: Session = Depends(get_db)):
    return db.query(PurchaseInvoice).filter_by(company_id=company_id).order_by(PurchaseInvoice.id.desc()).all()
# ---------- Partners: Search and Update ----------

class PartnerUpdate(BaseModel):
    company_id: int
    name: str
    partner_type: str
    phone: str = ""

@app.get("/partners/search")
def search_partners(
    company_id: int,
    q: str = "",
    partner_type: str = "",
    db: Session = Depends(get_db)
):
    query = db.query(Partner).filter(
        Partner.company_id == company_id
    )

    if q.strip():
        query = query.filter(Partner.name.ilike(f"%{q.strip()}%"))

    if partner_type in ("customer", "supplier"):
        query = query.filter(Partner.partner_type == partner_type)

    return query.order_by(Partner.id.desc()).all()


@app.put("/partners/{partner_id}")
def update_partner(
    partner_id: int,
    data: PartnerUpdate,
    db: Session = Depends(get_db)
):
    if data.partner_type not in ("customer", "supplier"):
        raise HTTPException(400, "نوع الطرف غير صحيح")

    item = db.query(Partner).filter_by(
        id=partner_id,
        company_id=data.company_id
    ).first()

    if not item:
        raise HTTPException(404, "العميل أو المورد غير موجود")

    if not data.name.strip():
        raise HTTPException(400, "الاسم مطلوب")

    item.name = data.name.strip()
    item.partner_type = data.partner_type
    item.phone = data.phone.strip()

    db.commit()
    db.refresh(item)

    return {
        "message": "تم تحديث البيانات بنجاح",
        "partner": {
            "id": item.id,
            "name": item.name,
            "partner_type": item.partner_type,
            "phone": item.phone
        }
    }
