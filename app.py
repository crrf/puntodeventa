from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from models import db, Producto, Movimiento
from forms import ProductoForm, MovimientoForm
from datetime import datetime, timedelta
from sqlalchemy import func
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'tu-clave-secreta-cambiala'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventario.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Crear tablas
with app.app_context():
    db.create_all()

# Página principal - Dashboard
@app.route('/')
def index():
    # Estadísticas
    total_productos = Producto.query.count()
    productos_bajo_stock = Producto.query.filter(Producto.stock_actual <= Producto.stock_minimo).count()
    
    # Productos con stock bajo (para mostrar en rojo)
    productos_criticos = Producto.query.filter(Producto.stock_actual <= Producto.stock_minimo).all()
    
    # Últimos movimientos
    ultimos_movimientos = Movimiento.query.order_by(Movimiento.fecha.desc()).limit(10).all()
    
    return render_template('index.html', 
                         total_productos=total_productos,
                         productos_bajo_stock=productos_bajo_stock,
                         productos_criticos=productos_criticos,
                         movimientos=ultimos_movimientos)

# Gestión de Productos
@app.route('/productos')
def productos():
    productos = Producto.query.order_by(Producto.nombre).all()
    return render_template('productos.html', productos=productos)

@app.route('/productos/nuevo', methods=['GET', 'POST'])
def nuevo_producto():
    form = ProductoForm()
    if form.validate_on_submit():
        producto = Producto(
            codigo=form.codigo.data,
            nombre=form.nombre.data,
            descripcion=form.descripcion.data,
            categoria=form.categoria.data,
            precio_compra=form.precio_compra.data,
            precio_venta=form.precio_venta.data,
            stock_minimo=form.stock_minimo.data
        )
        db.session.add(producto)
        db.session.commit()
        flash('Producto creado exitosamente', 'success')
        return redirect(url_for('productos'))
    return render_template('producto_form.html', form=form, titulo='Nuevo Producto')

@app.route('/productos/editar/<int:id>', methods=['GET', 'POST'])
def editar_producto(id):
    producto = Producto.query.get_or_404(id)
    form = ProductoForm(obj=producto)
    if form.validate_on_submit():
        producto.codigo = form.codigo.data
        producto.nombre = form.nombre.data
        producto.descripcion = form.descripcion.data
        producto.categoria = form.categoria.data
        producto.precio_compra = form.precio_compra.data
        producto.precio_venta = form.precio_venta.data
        producto.stock_minimo = form.stock_minimo.data
        db.session.commit()
        flash('Producto actualizado', 'success')
        return redirect(url_for('productos'))
    return render_template('producto_form.html', form=form, titulo='Editar Producto')

# Movimientos de Inventario
@app.route('/movimientos')
def movimientos():
    movimientos = Movimiento.query.order_by(Movimiento.fecha.desc()).all()
    return render_template('movimientos.html', movimientos=movimientos)

@app.route('/movimientos/nuevo', methods=['GET', 'POST'])
def nuevo_movimiento():
    form = MovimientoForm()
    # Llenar el select con productos
    form.producto_id.choices = [(p.id, f"{p.codigo} - {p.nombre} (Stock: {p.stock_actual})") 
                                for p in Producto.query.order_by(Producto.nombre).all()]
    
    if form.validate_on_submit():
        producto = Producto.query.get(form.producto_id.data)
        
        # Crear movimiento
        movimiento = Movimiento(
            producto_id=form.producto_id.data,
            tipo=form.tipo.data,
            cantidad=form.cantidad.data,
            precio_unitario=form.precio_unitario.data,
            concepto=form.concepto.data,
            fecha=form.fecha.data or datetime.now(),
            usuario='admin'  # Podrías agregar sistema de login después
        )
        
        # Actualizar stock
        if form.tipo.data == 'entrada':
            producto.stock_actual += form.cantidad.data
        else:  # salida
            if producto.stock_actual >= form.cantidad.data:
                producto.stock_actual -= form.cantidad.data
            else:
                flash(f'Error: Stock insuficiente. Stock actual: {producto.stock_actual}', 'danger')
                return render_template('movimiento_form.html', form=form, titulo='Nuevo Movimiento')
        
        db.session.add(movimiento)
        db.session.commit()
        flash('Movimiento registrado exitosamente', 'success')
        return redirect(url_for('movimientos'))
    
    return render_template('movimiento_form.html', form=form, titulo='Nuevo Movimiento')

# Reportes
@app.route('/reportes')
def reportes():
    return render_template('reportes.html')

@app.route('/api/reportes/productos-mas-vendidos')
def productos_mas_vendidos():
    periodo = request.args.get('periodo', 'semana')  # semana, mes
    
    # Calcular fecha inicial según período
    hoy = datetime.now()
    if periodo == 'semana':
        fecha_inicio = hoy - timedelta(days=7)
    else:  # mes
        fecha_inicio = hoy - timedelta(days=30)
    
    # Consultar movimientos de salida (ventas)
    resultados = db.session.query(
        Producto.nombre,
        Producto.codigo,
        func.sum(Movimiento.cantidad).label('total_vendido'),
        func.sum(Movimiento.total).label('ingresos')
    ).join(Movimiento).filter(
        Movimiento.tipo == 'salida',
        Movimiento.fecha >= fecha_inicio
    ).group_by(Producto.id).order_by(func.sum(Movimiento.cantidad).desc()).limit(10).all()
    
    return jsonify([{
        'nombre': r.nombre,
        'codigo': r.codigo,
        'cantidad': r.total_vendido,
        'ingresos': float(r.ingresos) if r.ingresos else 0
    } for r in resultados])

@app.route('/api/reportes/stock-bajo')
def reporte_stock_bajo():
    productos = Producto.query.filter(Producto.stock_actual <= Producto.stock_minimo).all()
    return jsonify([{
        'id': p.id,
        'codigo': p.codigo,
        'nombre': p.nombre,
        'stock_actual': p.stock_actual,
        'stock_minimo': p.stock_minimo,
        'diferencia': p.stock_minimo - p.stock_actual
    } for p in productos])

@app.route('/api/reportes/valor-inventario')
def valor_inventario():
    productos = Producto.query.all()
    total_compra = sum(p.stock_actual * p.precio_compra for p in productos)
    total_venta = sum(p.stock_actual * p.precio_venta for p in productos)
    
    return jsonify({
        'valor_compra': total_compra,
        'valor_venta': total_venta,
        'ganancia_potencial': total_venta - total_compra
    })

if __name__ == '__main__':
    app.run(debug=True)