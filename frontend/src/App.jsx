import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { api, login, logout, SESSION_EXPIRED_EVENT } from "./api";

const money = (value) => new Intl.NumberFormat("es-CL", {
  style: "currency", currency: "CLP", maximumFractionDigits: 0,
}).format(value);

function localDateValue() {
  const date = new Date();
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 10);
}

function ErrorBox({ error }) {
  if (!error) return null;
  return <div className="error" role="alert">
    {typeof error === "string" ? error : JSON.stringify(error)}
  </div>;
}

function Pagination({ page, hasPrevious, hasNext, onChange }) {
  if (!hasPrevious && !hasNext) return null;
  return <div className="pagination">
    <button className="secondary" disabled={!hasPrevious} onClick={() => onChange(page - 1)}>Anterior</button>
    <span>Página {page}</span>
    <button className="secondary" disabled={!hasNext} onClick={() => onChange(page + 1)}>Siguiente</button>
  </div>;
}

function SessionExpiryRedirect() {
  const navigate = useNavigate();
  useEffect(() => {
    const redirectToLogin = () => navigate("/login", { replace: true });
    window.addEventListener(SESSION_EXPIRED_EVENT, redirectToLogin);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, redirectToLogin);
  }, [navigate]);
  return null;
}

function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function submit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      await login(username, password);
      const me = await api("/api/me/");
      localStorage.setItem("user", JSON.stringify(me));
      navigate(
        me.role === "encargado" ? "/encargado" : me.role === "barista" ? "/pedidos" : "/catalogo",
        { replace: true },
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return <main className="login-page">
    <form className="card login" onSubmit={submit}>
      <h1>Cafetería Fiores</h1>
      <label>Usuario<input value={username} onChange={(e) => setUsername(e.target.value)} required /></label>
      <label>Contraseña<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
      <ErrorBox error={error} />
      <button disabled={loading}>{loading ? "Ingresando..." : "Iniciar sesión"}</button>
    </form>
  </main>;
}

function Layout({ user, children }) {
  const navigate = useNavigate();
  function signOut() {
    logout();
    navigate("/login", { replace: true });
  }
  return <>
    <header>
      <strong>Cafetería Fiores</strong>
      <nav>
        {user.role === "cliente" && <>
          <a href="/catalogo">Catálogo</a>
          <a href="/pedidos">Mis pedidos</a>
        </>}
        {user.role === "encargado" && <>
          <a href="/encargado">Productos</a>
          <a href="/pedidos">Pedidos</a>
        </>}
        {user.role === "barista" && <a href="/pedidos">Pedidos</a>}
        <span>{user.username} · {user.role}</span>
        <button className="link" onClick={signOut}>Cerrar sesión</button>
      </nav>
    </header>
    <main>{children}</main>
  </>;
}

function Protected({ role, children }) {
  const location = useLocation();
  const userText = localStorage.getItem("user");
  if (!localStorage.getItem("access") || !userText) return <Navigate to="/login" state={{ from: location }} replace />;
  const user = JSON.parse(userText);
  if (role && user.role !== role) return <main><div className="error">Acceso denegado.</div></main>;
  return <Layout user={user}>{children}</Layout>;
}

function Catalog() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [cart, setCart] = useState({});
  const [pickup, setPickup] = useState("");
  const [observation, setObservation] = useState("");
  const [page, setPage] = useState(1);
  const [hasPrevious, setHasPrevious] = useState(false);
  const [hasNext, setHasNext] = useState(false);
  const [loading, setLoading] = useState(true);
  const [operation, setOperation] = useState("");
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams();
      if (search) params.set("search", search);
      if (category) params.set("category", category);
      params.set("page", String(page));
      const [catalog, catalogCategories] = await Promise.all([
        api(`/api/productos/?${params}`),
        api("/api/categorias/"),
      ]);
      setProducts(catalog.results || catalog);
      setCategories(catalogCategories.results || catalogCategories);
      setHasPrevious(Boolean(catalog.previous));
      setHasNext(Boolean(catalog.next));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => { load(); }, [search, category, page]);

  function add(product) {
    setCart((current) => {
      const quantity = current[product.id]?.quantity || 0;
      const total = Object.values(current).reduce((sum, item) => sum + item.quantity, 0);
      if (total >= 10 || quantity >= product.stock) return current;
      return { ...current, [product.id]: { product, quantity: quantity + 1 } };
    });
  }
  function changeQuantity(productId, delta) {
    setCart((current) => {
      const item = current[productId];
      if (!item) return current;
      const quantity = item.quantity + delta;
      if (quantity <= 0) {
        const updated = { ...current };
        delete updated[productId];
        return updated;
      }
      const total = Object.values(current).reduce((sum, cartItem) => sum + cartItem.quantity, 0);
      if (quantity > item.product.stock || (delta > 0 && total >= 10)) return current;
      return { ...current, [productId]: { ...item, quantity } };
    });
  }
  const count = Object.values(cart).reduce((sum, item) => sum + item.quantity, 0);
  const cartTotal = Object.values(cart).reduce(
    (sum, item) => sum + item.product.price * item.quantity,
    0
  );

  async function createOrder(event) {
    event.preventDefault();
    setLoading(true);
    setOperation("");
    setError("");
    try {
      await api("/api/pedidos/", {
        method: "POST",
        body: JSON.stringify({
          pickup_at: pickup,
          observation,
          items: Object.entries(cart).map(([product, item]) => ({
            product: Number(product),
            quantity: item.quantity,
          })),
        }),
      });
      setCart({});
      setOperation("Pedido creado correctamente.");
    } catch (err) {
      setError(err.data || err.message);
    } finally {
      setLoading(false);
    }
  }

  return <>
    <h1>Catálogo</h1>
    <div className="toolbar">
      <input placeholder="Buscar por nombre o código" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
      <select value={category} onChange={(e) => { setCategory(e.target.value); setPage(1); }}>
        <option value="">Todas las categorías</option>
        {categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
      </select>
    </div>
    {operation && <div className="success">{operation}</div>}
    <ErrorBox error={error} />
    {loading ? <p>Cargando...</p> : <div className="grid">
      {products.map((product) => <article className="card" key={product.id}>
        <h3>{product.name}</h3>
        <p className="code">{product.code}</p>
        <p>{product.category_name}</p>
        <strong>{money(product.price)}</strong>
        {!product.available || product.stock === 0
          ? <p className="sold-out">Agotado / No disponible</p>
          : <button onClick={() => add(product)} disabled={count >= 10 || (cart[product.id]?.quantity || 0) >= product.stock}>
              Agregar{cart[product.id]?.quantity ? ` (${cart[product.id].quantity})` : ""}
            </button>}
      </article>)}
    </div>}
    {!loading && <Pagination
      page={page}
      hasPrevious={hasPrevious}
      hasNext={hasNext}
      onChange={setPage}
    />}
    {count > 0 && <form className="card cart" onSubmit={createOrder}>
      <h2>Carrito · {count}/10 unidad(es)</h2>
      <ul className="cart-items">
        {Object.entries(cart).map(([productId, item]) => <li key={productId}>
          <span>{item.product.name} · {money(item.product.price * item.quantity)}</span>
          <div className="quantity-controls">
            <button type="button" className="secondary" aria-label={`Quitar una unidad de ${item.product.name}`} onClick={() => changeQuantity(productId, -1)}>−</button>
            <span>{item.quantity}</span>
            <button
              type="button"
              className="secondary"
              aria-label={`Agregar una unidad de ${item.product.name}`}
              disabled={count >= 10 || item.quantity >= item.product.stock}
              onClick={() => changeQuantity(productId, 1)}
            >+</button>
            <button type="button" className="danger" onClick={() => changeQuantity(productId, -item.quantity)}>Quitar</button>
          </div>
        </li>)}
      </ul>
      <p className="cart-total">Total: {money(cartTotal)}</p>
      <label>Hora de retiro<input type="datetime-local" value={pickup} onChange={(e) => setPickup(e.target.value)} required /></label>
      <label>Observación<textarea value={observation} onChange={(e) => setObservation(e.target.value)} /></label>
      <button disabled={loading}>{loading ? "Procesando..." : "Confirmar pedido"}</button>
    </form>}
  </>;
}

function ManagerProducts() {
  const empty = { name: "", category: "", description: "", price: "", stock: "", available: true };
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [form, setForm] = useState(empty);
  const [editing, setEditing] = useState(null);
  const [page, setPage] = useState(1);
  const [hasPrevious, setHasPrevious] = useState(false);
  const [hasNext, setHasNext] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [operation, setOperation] = useState("");

  async function load(targetPage = page) {
    setLoading(true);
    try {
      const [productData, categoryData] = await Promise.all([
        api(`/api/productos/?page=${targetPage}`),
        api("/api/categorias/"),
      ]);
      setProducts(productData.results || productData);
      setCategories(categoryData.results || categoryData);
      setHasPrevious(Boolean(productData.previous));
      setHasNext(Boolean(productData.next));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => { load(); }, [page]);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setOperation("");
    setLoading(true);
    try {
      const payload = { ...form, category: Number(form.category), price: Number(form.price), stock: Number(form.stock) };
      const savedProduct = editing
        ? await api(`/api/productos/${editing}/`, { method: "PATCH", body: JSON.stringify(payload) })
        : await api("/api/productos/", { method: "POST", body: JSON.stringify(payload) });
      setForm(empty);
      setEditing(null);
      setOperation(editing ? "Producto actualizado." : `Producto creado con código ${savedProduct.code}.`);
      const targetPage = editing ? page : 1;
      setPage(targetPage);
      await load(targetPage);
    } catch (err) {
      setError(err.data || err.message);
    } finally {
      setLoading(false);
    }
  }

  function edit(product) {
    setEditing(product.id);
    setForm({ ...product, category: String(product.category), price: String(product.price), stock: String(product.stock) });
  }
  async function remove(product) {
    if (!window.confirm(`¿Eliminar ${product.name}?`)) return;
    setError("");
    setOperation("");
    try {
      await api(`/api/productos/${product.id}/`, { method: "DELETE" });
      setOperation("Producto eliminado.");
      const targetPage = products.length === 1 && page > 1 ? page - 1 : page;
      setPage(targetPage);
      await load(targetPage);
    } catch (err) {
      setError(err.data || err.message);
    }
  }

  return <>
    <h1>Gestión de productos</h1>
    {operation && <div className="success">{operation}</div>}
    <ErrorBox error={error} />
    <form className="card form" onSubmit={submit}>
      <h2>{editing ? "Editar producto" : "Nuevo producto"}</h2>
      {editing && <p>Código asignado: {form.code}</p>}
      {["name", "description", "price", "stock"].map((field) => <label key={field}>
        {field === "name" ? "Nombre" : field === "description" ? "Descripción" : field === "price" ? "Precio" : "Stock"}
        <input type={field === "price" || field === "stock" ? "number" : "text"} value={form[field]} onChange={(e) => setForm({ ...form, [field]: e.target.value })} required={field !== "description"} />
        {error && typeof error === "object" && error[field] && <small className="field-error">{error[field].join?.(" ") || error[field]}</small>}
      </label>)}
      <label>Categoría<select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} required>
        <option value="">Seleccione</option>{categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
      </select>
        {error && typeof error === "object" && error.category &&
          <small className="field-error">{error.category.join?.(" ") || error.category}</small>}
      </label>
      <label className="checkbox"><input type="checkbox" checked={form.available} onChange={(e) => setForm({ ...form, available: e.target.checked })} /> Disponible</label>
      <button disabled={loading}>{loading ? "Guardando..." : "Guardar"}</button>
      {editing && <button type="button" className="secondary" onClick={() => { setEditing(null); setForm(empty); }}>Cancelar edición</button>}
    </form>
    {loading ? <p>Cargando...</p> : <div className="grid">
      {products.map((product) => <article className="card" key={product.id}>
        <h3>{product.name}</h3><p>{product.code}</p><p>{money(product.price)} · Stock: {product.stock}</p>
        <div className="actions"><button onClick={() => edit(product)}>Editar</button><button className="danger" onClick={() => remove(product)}>Eliminar</button></div>
      </article>)}
    </div>}
    {!loading && <Pagination
      page={page}
      hasPrevious={hasPrevious}
      hasNext={hasNext}
      onChange={setPage}
    />}
  </>;
}

function Orders() {
  const user = JSON.parse(localStorage.getItem("user") || "{}");
  const isOrderStaff = user.role === "encargado" || user.role === "barista";
  const [orders, setOrders] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [pickupDate, setPickupDate] = useState(localDateValue());
  const [page, setPage] = useState(1);
  const [hasPrevious, setHasPrevious] = useState(false);
  const [hasNext, setHasNext] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [operation, setOperation] = useState("");

  async function load(targetPage = page, targetStatus = statusFilter, targetDate = pickupDate) {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({ page: String(targetPage) });
      if (isOrderStaff) {
        params.set("date", targetDate);
        if (targetStatus) params.set("status", targetStatus);
      }
      const data = await api(`/api/pedidos/?${params}`);
      setOrders(data.results || data);
      setHasPrevious(Boolean(data.previous));
      setHasNext(Boolean(data.next));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => { load(); }, [page, statusFilter, pickupDate]);

  async function cancelOrder(order) {
    if (!window.confirm(`¿Cancelar el pedido #${order.id}?`)) return;
    try {
      await api(`/api/pedidos/${order.id}/cancelar/`, { method: "POST", body: "{}" });
      setOperation("Pedido cancelado y stock repuesto.");
      await load(page, statusFilter, pickupDate);
    } catch (err) {
      setError(err.data || err.message);
    }
  }

  async function advance(order) {
    const next = {
      pendiente: "en_preparacion",
      en_preparacion: "listo",
      listo: "entregado",
    }[order.status];
    if (!next) return;
    try {
      await api(`/api/pedidos/${order.id}/avanzar/`, {
        method: "POST",
        body: JSON.stringify({ status: next }),
      });
      setOperation("Estado actualizado.");
      await load(page, statusFilter, pickupDate);
    } catch (err) {
      setError(err.data || err.message);
    }
  }

  return <>
    <h1>{isOrderStaff ? "Pedidos del día" : "Mis pedidos"}</h1>
    {isOrderStaff && <div className="toolbar">
      <label>Fecha de retiro
        <input type="date" value={pickupDate} onChange={(event) => {
          setPickupDate(event.target.value);
          setPage(1);
        }} />
      </label>
      <label>Filtrar por estado
        <select value={statusFilter} onChange={(event) => {
          setStatusFilter(event.target.value);
          setPage(1);
        }}>
          <option value="">Todos los estados</option>
          <option value="pendiente">Pendiente</option>
          <option value="en_preparacion">En preparación</option>
          <option value="listo">Listo</option>
          <option value="entregado">Entregado</option>
          <option value="cancelado">Cancelado</option>
        </select>
      </label>
    </div>}
    {operation && <div className="success">{operation}</div>}
    <ErrorBox error={error} />
    {loading ? <p>Cargando...</p> : <div className="list">
      {orders.map((order) => <article className="card" key={order.id}>
        <div className="order-heading"><h3>Pedido #{order.id}</h3><strong>{order.status_label}</strong></div>
        {order.customer_username && <p>Cliente: {order.customer_username}</p>}
        <p>Retiro: {new Date(order.pickup_at).toLocaleString("es-CL")}</p>
        <p>Observación: {order.observation || "-"}</p>
        <ul className="order-items">
          {order.items.map((item) => <li key={item.id}>
            {item.quantity} × {item.product_name} ({item.product_code}) · {money(item.subtotal)}
          </li>)}
        </ul>
        <p><strong>Total: {money(order.total)}</strong></p>
        {user.role === "cliente" && order.status === "pendiente" &&
          <button className="danger" onClick={() => cancelOrder(order)}>Cancelar</button>}
        {isOrderStaff && order.status !== "entregado" && order.status !== "cancelado" &&
          <button onClick={() => advance(order)}>Avanzar estado</button>}
      </article>)}
      {orders.length === 0 && <p>No hay pedidos para mostrar.</p>}
    </div>}
    {!loading && <Pagination
      page={page}
      hasPrevious={hasPrevious}
      hasNext={hasNext}
      onChange={setPage}
    />}
  </>;
}

export default function App() {
  return <>
    <SessionExpiryRedirect />
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="/catalogo" element={<Protected role="cliente"><Catalog /></Protected>} />
      <Route path="/pedidos" element={<Protected><Orders /></Protected>} />
      <Route path="/encargado" element={<Protected role="encargado"><ManagerProducts /></Protected>} />
      <Route path="/encargado/pedidos" element={<Protected role="encargado"><Orders /></Protected>} />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  </>;
}
