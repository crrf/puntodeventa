from flask_wtf import FlaskForm
from wtforms import StringField, FloatField, IntegerField, SelectField, TextAreaField, DateField
from wtforms.validators import DataRequired, NumberRange, Optional

class ProductoForm(FlaskForm):
    codigo = StringField('Código', validators=[DataRequired()])
    nombre = StringField('Nombre', validators=[DataRequired()])
    descripcion = TextAreaField('Descripción')
    categoria = StringField('Categoría')
    precio_compra = FloatField('Precio de Compra', validators=[NumberRange(min=0)])
    precio_venta = FloatField('Precio de Venta', validators=[NumberRange(min=0)])
    stock_minimo = IntegerField('Stock Mínimo', validators=[NumberRange(min=0)], default=5)

class MovimientoForm(FlaskForm):
    producto_id = SelectField('Producto', coerce=int, validators=[DataRequired()])
    tipo = SelectField('Tipo de Movimiento', choices=[('entrada', 'Entrada'), ('salida', 'Salida')])
    cantidad = IntegerField('Cantidad', validators=[DataRequired(), NumberRange(min=1)])
    precio_unitario = FloatField('Precio Unitario', validators=[Optional()])
    concepto = TextAreaField('Concepto')
    fecha = DateField('Fecha', format='%Y-%m-%d')