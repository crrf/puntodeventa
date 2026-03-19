from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Producto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(50), unique=True, nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.Text)
    categoria = db.Column(db.String(50))
    precio_compra = db.Column(db.Float, default=0)
    precio_venta = db.Column(db.Float, default=0)
    stock_actual = db.Column(db.Integer, default=0)
    stock_minimo = db.Column(db.Integer, default=5)
    fecha_creacion = db.Column(db.DateTime, default=datetime.now)
    
    # Relación con movimientos
    movimientos = db.relationship('Movimiento', backref='producto', lazy=True)
    
    @property
    def stock_bajo(self):
        return self.stock_actual <= self.stock_minimo

class Movimiento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    producto_id = db.Column(db.Integer, db.ForeignKey('producto.id'), nullable=False)
    tipo = db.Column(db.String(10))  # 'entrada' o 'salida'
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario = db.Column(db.Float)  # Precio en el momento del movimiento
    total = db.Column(db.Float)  # cantidad * precio_unitario
    concepto = db.Column(db.String(200))
    fecha = db.Column(db.DateTime, default=datetime.now)
    usuario = db.Column(db.String(50))  # Quién registró el movimiento
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.total = self.cantidad * self.precio_unitario if self.precio_unitario else 0