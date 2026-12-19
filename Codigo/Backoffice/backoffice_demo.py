"""
Demo gráfica del Sistema BeSo - Backoffice Seguro.

Integra los componentes reales RulesComponent y RatesComponent_Experiment2
junto con los Mocks del dominio, contratos icontract, verificación de integridad
mediante hash SHA-256 y control de privilegios mínimos asistido por IA.
"""

from datetime import datetime
from math import isclose
from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from icontract.errors import ViolationError

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from Backoffice.Mocks.attribute import Attribute
from Backoffice.Mocks.category import Category
from Backoffice.Mocks.mock_repository import MockRepository
from Backoffice.Mocks.rate import MockRatesAPI, Rate, RateStatus
from Backoffice.Mocks.rule import Rule
from Backoffice.RatesComponent_Experiment2.src.rates_component.rates_component import (
    AdminSession,
    DISCARD_RATES,
    READ_RATES,
    RatesComponent,
)
from Backoffice.RulesComponent.src.rules_component.rules_component import RulesComponent

FONT_UI = "Segoe UI"
STYLE_CARD = "Card.TFrame"
STYLE_TITLE = "Title.TLabel"
STYLE_SUB = "Sub.TLabel"


class BackofficeBeSoDemo(tk.Tk):
    """Ventana principal de demostración del Backoffice Seguro de BeSo."""

    def __init__(self):
        super().__init__()
        self.title("Sistema BeSo - Backoffice Seguro (Demo Integrada)")
        self.geometry("1220x730")
        self.configure(bg="#EEF2F6")
        self.minsize(1060, 650)

        self.sesion_activa = True
        self.admin_session = AdminSession(
            admin_id="admin-01",
            permissions=frozenset({READ_RATES, DISCARD_RATES}),
            role="admin",
        )

        self._inicializar_modelo_y_componentes()

        self.spinboxes_pesos: dict[Attribute, tk.IntVar] = {}
        self.map_rates_ui: dict[str, Rate] = {}
        self.regla_actual: Rule | None = None

        self._configurar_estilos()
        self._construir_header()
        self._construir_workspace()
        self._construir_statusbar()
        self._registrar_auditoria(
            f"Sistema iniciado. Sesión '{self.admin_session.admin_id}' verificada."
        )

    def _inicializar_modelo_y_componentes(self) -> None:
        """Instancia categorías, atributos, reglas con hash SHA-256 y valoraciones mock."""
        self.repo_rules = MockRepository()
        self.rules_component = RulesComponent(self.repo_rules)

        self.cat_comida = Category("Alimentación y Gastronomía")
        self.cat_ropa = Category("Moda y Textil")
        self.categorias = {
            self.cat_comida.name: self.cat_comida,
            self.cat_ropa.name: self.cat_ropa,
        }

        attr_sabor = Attribute("Sabor y Textura", frozenset({self.cat_comida}))
        attr_frescura = Attribute("Frescura y Conservación", frozenset({self.cat_comida}))
        attr_envase = Attribute("Sostenibilidad Envase", frozenset({self.cat_comida}))
        attr_calidad_precio = Attribute(
            "Relación Calidad-Precio", frozenset({self.cat_comida, self.cat_ropa})
        )
        attr_tejido = Attribute("Calidad de Tejido", frozenset({self.cat_ropa}))
        attr_cuidado = Attribute("Facilidad de Cuidado", frozenset({self.cat_ropa}))
        attr_diseno = Attribute("Diseño y Ajuste", frozenset({self.cat_ropa}))

        self.atributos_por_categoria: dict[str, list[Attribute]] = {
            self.cat_comida.name: [
                attr_sabor,
                attr_frescura,
                attr_calidad_precio,
                attr_envase,
            ],
            self.cat_ropa.name: [
                attr_tejido,
                attr_cuidado,
                attr_calidad_precio,
                attr_diseno,
            ],
        }

        regla_comida = self.rules_component.create_rule(
            "Regla Estándar Alimentación",
            {
                attr_sabor: 45.0,
                attr_frescura: 30.0,
                attr_calidad_precio: 25.0,
            },
        )
        self.rules_component.assign_rule_to_category(self.cat_comida, regla_comida.id)

        regla_ropa = self.rules_component.create_rule(
            "Regla Estándar Textil",
            {
                attr_tejido: 50.0,
                attr_cuidado: 20.0,
                attr_calidad_precio: 30.0,
            },
        )
        self.rules_component.assign_rule_to_category(self.cat_ropa, regla_ropa.id)

        rate_1 = Rate(
            rule_id=regla_comida.id,
            weights={attr_sabor: 1.0, attr_frescura: 1.0, attr_calidad_precio: 1.0},
            flagged_by_ai=True,
            ai_reason="Anomalía IA: Patrón de spam repetitivo (1.0 en todo)",
        )
        rate_2 = Rate(
            rule_id=regla_comida.id,
            weights={attr_sabor: 4.5, attr_frescura: 5.0, attr_calidad_precio: 4.0},
            flagged_by_ai=False,
        )
        rate_3 = Rate(
            rule_id=regla_ropa.id,
            weights={attr_tejido: 5.0, attr_cuidado: 4.5, attr_calidad_precio: 5.0},
            flagged_by_ai=True,
            ai_reason="Sospecha IA (Posible Falso Positivo): Puntuación muy alta",
        )
        rate_4 = Rate(
            rule_id=regla_ropa.id,
            weights={attr_tejido: 4.0, attr_cuidado: 3.5, attr_calidad_precio: 4.0},
            flagged_by_ai=False,
        )

        self.mock_rates_api = MockRatesAPI([rate_1, rate_2, rate_3, rate_4])
        self.rates_component = RatesComponent(
            self.mock_rates_api,
            self._obtener_sesion_actual,
        )

    def _obtener_sesion_actual(self) -> AdminSession | None:
        """Proveedor dinámico de sesión administrativa para RatesComponent."""
        return self.admin_session if self.sesion_activa else None

    def _configurar_estilos(self) -> None:
        """Define los estilos visuales modernos de la interfaz."""
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(STYLE_CARD, background="#FFFFFF")
        style.configure(
            STYLE_TITLE,
            background="#FFFFFF",
            foreground="#1E293B",
            font=(FONT_UI, 12, "bold"),
        )
        style.configure(
            STYLE_SUB,
            background="#FFFFFF",
            foreground="#64748B",
            font=(FONT_UI, 9),
        )
        style.configure("Treeview", font=(FONT_UI, 9), rowheight=34)
        style.configure(
            "Treeview.Heading",
            font=(FONT_UI, 9, "bold"),
            background="#F1F5F9",
            foreground="#1E293B",
        )

    def _construir_header(self) -> None:
        """Construye la barra superior con estado de sesión administrativa."""
        header = tk.Frame(self, bg="#1E293B", height=68, padx=20)
        header.pack(fill="x")
        header.pack_propagate(False)

        left = tk.Frame(header, bg="#1E293B")
        left.pack(side="left", pady=12)
        tk.Label(
            left,
            text="🛡 Sistema BeSo - Panel de Administración Seguro",
            bg="#1E293B",
            fg="#FFFFFF",
            font=(FONT_UI, 14, "bold"),
        ).pack(anchor="w")
        tk.Label(
            left,
            text="Backoffice | RulesComponent (CRUD + SHA-256) & RatesComponent (Privilegios Mínimos + IA)",
            bg="#1E293B",
            fg="#94A3B8",
            font=(FONT_UI, 9),
        ).pack(anchor="w")

        right = tk.Frame(header, bg="#334155", padx=12, pady=6)
        right.pack(side="right", pady=14)

        self.lbl_sesion = tk.Label(
            right,
            text=f"✔ Sesión Activa: {self.admin_session.admin_id} (Rol: {self.admin_session.role})",
            bg="#334155",
            fg="#4ADE80",
            font=(FONT_UI, 9, "bold"),
        )
        self.lbl_sesion.pack(side="left", padx=(0, 12))

        self.btn_sesion = tk.Button(
            right,
            text="Simular Cierre Sesión",
            bg="#475569",
            fg="#FFFFFF",
            activebackground="#64748B",
            relief="flat",
            font=(FONT_UI, 9),
            padx=10,
            command=self._alternar_sesion,
        )
        self.btn_sesion.pack(side="right")

    def _construir_workspace(self) -> None:
        """Crea el espacio de trabajo dividido en dos tarjetas principales."""
        main = tk.Frame(self, bg="#EEF2F6", padx=20, pady=20)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        self._construir_panel_rules(main)
        self._construir_panel_rates(main)

    def _construir_panel_rules(self, parent: tk.Frame) -> None:
        """Construye la tarjeta visual conectada a RulesComponent."""
        card = ttk.Frame(parent, style=STYLE_CARD, padding=20)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        ttk.Label(
            card, text="Rules Component - Reglas y Pesos", style=STYLE_TITLE
        ).pack(anchor="w")
        ttk.Label(
            card,
            text="Gestión completa de reglas y ponderaciones protegida con icontract y SHA-256",
            style=STYLE_SUB,
        ).pack(anchor="w", pady=(0, 12))

        cat_row = tk.Frame(card, bg="#FFFFFF")
        cat_row.pack(fill="x", pady=(0, 8))
        tk.Label(
            cat_row,
            text="Categoría:",
            bg="#FFFFFF",
            fg="#334155",
            font=(FONT_UI, 10, "bold"),
        ).pack(side="left", padx=(0, 8))

        self.combo_categoria = ttk.Combobox(
            cat_row,
            values=list(self.categorias.keys()),
            state="readonly",
            width=26,
        )
        self.combo_categoria.current(0)
        self.combo_categoria.pack(side="left")
        self.combo_categoria.bind(
            "<<ComboboxSelected>>", lambda e: self._cargar_regla_categoria()
        )

        tk.Button(
            cat_row,
            text="+ Nueva Regla",
            bg="#16A34A",
            fg="#FFFFFF",
            relief="flat",
            font=(FONT_UI, 9, "bold"),
            padx=10,
            pady=3,
            command=self._abrir_dialogo_nueva_regla,
        ).pack(side="right", padx=(6, 0))

        tk.Button(
            cat_row,
            text="🗑 Eliminar Regla",
            bg="#FEE2E2",
            fg="#991B1B",
            relief="flat",
            font=(FONT_UI, 9, "bold"),
            padx=10,
            pady=3,
            command=self._eliminar_regla_actual,
        ).pack(side="right")

        rule_info_row = tk.Frame(card, bg="#FFFFFF")
        rule_info_row.pack(fill="x", pady=(0, 10))

        self.lbl_nombre_regla = tk.Label(
            rule_info_row,
            text="Regla activa: -",
            bg="#FFFFFF",
            fg="#0F172A",
            font=(FONT_UI, 9, "bold"),
        )
        self.lbl_nombre_regla.pack(side="left")

        tk.Button(
            rule_info_row,
            text="+ Añadir Parámetro",
            bg="#E0E7FF",
            fg="#1E40AF",
            relief="flat",
            font=(FONT_UI, 8, "bold"),
            padx=8,
            pady=2,
            command=self._agregar_parametro_a_regla,
        ).pack(side="right")

        self.tabla_pesos = tk.Frame(
            card,
            bg="#F8FAFC",
            padx=12,
            pady=10,
            highlightbackground="#E2E8F0",
            highlightthickness=1,
        )
        self.tabla_pesos.pack(fill="both", expand=True, pady=(0, 10))

        self.lbl_suma = tk.Label(
            card, text="", bg="#FFFFFF", font=(FONT_UI, 10, "bold")
        )
        self.lbl_suma.pack(anchor="w", pady=(0, 4))

        self.lbl_hash = tk.Label(
            card,
            text="SHA-256: -",
            bg="#F1F5F9",
            fg="#334155",
            font=("Consolas", 8),
            padx=8,
            pady=4,
        )
        self.lbl_hash.pack(fill="x", pady=(0, 10))

        btns = tk.Frame(card, bg="#FFFFFF")
        btns.pack(fill="x")

        tk.Button(
            btns,
            text="Guardar Cambios",
            bg="#2563EB",
            fg="#FFFFFF",
            activebackground="#1D4ED8",
            relief="flat",
            font=(FONT_UI, 9, "bold"),
            padx=14,
            pady=6,
            command=self._guardar_regla_actual,
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            btns,
            text="Restablecer",
            bg="#E2E8F0",
            fg="#1E293B",
            relief="flat",
            font=(FONT_UI, 9),
            padx=12,
            pady=6,
            command=self._cargar_regla_categoria,
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            btns,
            text="⚠ Simular Manipulación",
            bg="#FEF3C7",
            fg="#92400E",
            relief="flat",
            font=(FONT_UI, 9, "bold"),
            padx=10,
            pady=6,
            command=self._simular_ataque_integridad,
        ).pack(side="right")

        self._cargar_regla_categoria()

    def _cargar_regla_categoria(self) -> None:
        """Consulta la regla asignada a la categoría y renderiza sus parámetros."""
        for widget in self.tabla_pesos.winfo_children():
            widget.destroy()
        self.spinboxes_pesos.clear()

        cat_nombre = self.combo_categoria.get()
        categoria = self.categorias[cat_nombre]

        try:
            regla = self.repo_rules.get_rule_for_category(categoria)
        except ValueError as exc:
            self._registrar_auditoria(f"ALERTA SEGURIDAD: {exc}")
            messagebox.showerror(
                "Violación de Integridad Detectada (SHA-256)",
                f"Se ha detectado una alteración no autorizada en los datos de la regla:\n\n{exc}",
            )
            return

        self.regla_actual = regla
        if regla is None:
            self.lbl_nombre_regla.config(text="Regla activa: Ninguna asignada")
            self.lbl_hash.config(text="SHA-256: Sin regla activa")
            self.lbl_suma.config(
                text="Pulsa '+ Nueva Regla' para crear y asignar una regla a esta categoría.",
                fg="#64748B",
            )
            return

        self.lbl_nombre_regla.config(text=f"Regla activa: {regla.name}")
        self.lbl_hash.config(text=f"SHA-256 Verificado: {regla.integrity_hash}")

        for attr, peso in regla.weights.items():
            self._renderizar_fila_atributo(attr, int(peso))

        self._actualizar_suma_visual()

    def _renderizar_fila_atributo(self, attr: Attribute, peso_inicial: int) -> None:
        """Dibuja una fila editable de atributo con botón para quitarlo."""
        fila = tk.Frame(self.tabla_pesos, bg="#FFFFFF", pady=6, padx=10)
        fila.pack(fill="x", pady=3)
        tk.Label(
            fila,
            text=attr.name,
            bg="#FFFFFF",
            fg="#1E293B",
            font=(FONT_UI, 10),
            width=23,
            anchor="w",
        ).pack(side="left")

        var = tk.IntVar(value=peso_inicial)
        spin = tk.Spinbox(
            fila,
            from_=0,
            to=100,
            textvariable=var,
            width=6,
            font=(FONT_UI, 10),
            command=self._actualizar_suma_visual,
        )
        spin.pack(side="left", padx=8)
        spin.bind("<KeyRelease>", lambda e: self._actualizar_suma_visual())
        self.spinboxes_pesos[attr] = var

        tk.Label(
            fila, text="%", bg="#FFFFFF", fg="#64748B", font=(FONT_UI, 10)
        ).pack(side="left")

        tk.Button(
            fila,
            text="✕",
            bg="#FEE2E2",
            fg="#991B1B",
            relief="flat",
            font=(FONT_UI, 8, "bold"),
            padx=6,
            command=lambda a=attr, f=fila: self._quitar_parametro_visual(a, f),
        ).pack(side="right")

    def _quitar_parametro_visual(self, attr: Attribute, fila: tk.Frame) -> None:
        """Elimina un atributo del editor actual asegurando que quede al menos uno."""
        if len(self.spinboxes_pesos) <= 1:
            messagebox.showwarning(
                "Contrato icontract",
                "Una regla debe contener al menos un atributo (no puede quedar vacía).",
            )
            return
        self.spinboxes_pesos.pop(attr, None)
        fila.destroy()
        self._actualizar_suma_visual()

    def _agregar_parametro_a_regla(self) -> None:
        """Permite añadir un atributo disponible de la categoría a la regla actual."""
        if self.regla_actual is None:
            messagebox.showinfo(
                "Sin regla", "Primero crea una regla para esta categoría."
            )
            return

        cat_nombre = self.combo_categoria.get()
        disponibles = [
            attr
            for attr in self.atributos_por_categoria[cat_nombre]
            if attr not in self.spinboxes_pesos
        ]
        if not disponibles:
            messagebox.showinfo(
                "Sin parámetros extra",
                "Todos los atributos disponibles de esta categoría ya están incluidos.",
            )
            return

        nuevo_attr = disponibles[0]
        self._renderizar_fila_atributo(nuevo_attr, 0)
        self._actualizar_suma_visual()
        self._registrar_auditoria(
            f"Parámetro '{nuevo_attr.name}' añadido al borrador de la regla."
        )

    def _abrir_dialogo_nueva_regla(self) -> None:
        """Crea una nueva regla mediante RulesComponent.create_rule() y la asigna."""
        cat_nombre = self.combo_categoria.get()
        categoria = self.categorias[cat_nombre]

        nombre = simpledialog.askstring(
            "Nueva Regla (RulesComponent)",
            f"Nombre de la nueva regla para '{cat_nombre}':",
            initialvalue=f"Regla Personalizada {len(self.rules_component.get_all_rules()) + 1}",
        )
        if nombre is None:
            return

        atributos_cat = self.atributos_por_categoria[cat_nombre]
        pesos_iniciales = {
            atributos_cat[0]: 60.0,
            atributos_cat[1]: 40.0,
        }

        try:
            nueva = self.rules_component.create_rule(nombre, pesos_iniciales)
            self.rules_component.assign_rule_to_category(categoria, nueva.id)
            self._cargar_regla_categoria()
            self._registrar_auditoria(
                f"Regla '{nueva.name}' creada y asignada. Hash: {nueva.integrity_hash[:12]}..."
            )
            messagebox.showinfo(
                "Regla Creada",
                f"Regla '{nueva.name}' creada con éxito y firmada con SHA-256.",
            )
        except (ViolationError, ValueError) as exc:
            self._registrar_auditoria(f"CONTRATO VIOLADO al crear regla: {exc}")
            messagebox.showerror("Error de Validación / Contrato", str(exc))

    def _eliminar_regla_actual(self) -> None:
        """Desasigna y elimina la regla actual usando RulesComponent."""
        if self.regla_actual is None:
            messagebox.showinfo(
                "Sin regla", "No hay ninguna regla asignada a esta categoría."
            )
            return

        cat_nombre = self.combo_categoria.get()
        categoria = self.categorias[cat_nombre]
        regla_id = self.regla_actual.id
        regla_nombre = self.regla_actual.name

        confirmar = messagebox.askyesno(
            "Eliminar Regla",
            f"¿Desasignar y eliminar la regla '{regla_nombre}' de '{cat_nombre}'?",
        )
        if not confirmar:
            return

        try:
            self.rules_component.unassign_rule_from_category(categoria)
            self.rules_component.delete_rule(regla_id)
            self._cargar_regla_categoria()
            self._registrar_auditoria(
                f"Regla '{regla_nombre}' desasignada y eliminada correctamente."
            )
            messagebox.showinfo(
                "Regla Eliminada",
                f"La regla '{regla_nombre}' ha sido desasignada y eliminada del sistema.",
            )
        except (ViolationError, ValueError, KeyError) as exc:
            self._registrar_auditoria(f"ERROR al eliminar regla: {exc}")
            messagebox.showerror("No se pudo eliminar la regla", str(exc))

    def _actualizar_suma_visual(self) -> None:
        """Actualiza el indicador visual de la suma de ponderaciones."""
        try:
            total = sum(int(v.get()) for v in self.spinboxes_pesos.values())
        except ValueError:
            self.lbl_suma.config(
                text="Suma total: Error (solo valores enteros)", fg="#DC2626"
            )
            return

        if total == 100:
            self.lbl_suma.config(text=f"Suma total: {total}% ✔", fg="#16A34A")
        else:
            self.lbl_suma.config(
                text=f"Suma total: {total}% (Debe sumar 100%)", fg="#D97706"
            )

    def _guardar_regla_actual(self) -> None:
        """Actualiza la regla usando RulesComponent real y recalcula su hash SHA-256."""
        if self.regla_actual is None:
            messagebox.showinfo(
                "Sin regla", "Crea primero una regla para guardar cambios."
            )
            return

        try:
            nuevos_pesos = {
                attr: float(var.get()) for attr, var in self.spinboxes_pesos.items()
            }
        except ValueError:
            messagebox.showerror(
                "Error de Validación", "Todos los pesos deben ser números enteros."
            )
            return

        if not isclose(sum(nuevos_pesos.values()), 100.0):
            messagebox.showwarning(
                "Validación de Ponderaciones",
                "La suma de los pesos de la categoría debe ser exactamente 100%.",
            )
            return

        try:
            actualizada = self.rules_component.update_rule(
                self.regla_actual.id,
                self.regla_actual.name,
                nuevos_pesos,
            )
            self.regla_actual = actualizada
            self.lbl_hash.config(
                text=f"SHA-256 Verificado: {actualizada.integrity_hash}"
            )
            self._registrar_auditoria(
                f"Regla '{actualizada.name}' actualizada. Nuevo hash: {actualizada.integrity_hash[:12]}..."
            )
            messagebox.showinfo(
                "Guardado Seguro",
                "Regla actualizada con éxito y firmada con nuevo hash SHA-256.",
            )
        except (ViolationError, ValueError) as exc:
            self._registrar_auditoria(f"Contrato rechazado en RulesComponent: {exc}")
            messagebox.showerror("Contrato icontract Violado", str(exc))

    def _simular_ataque_integridad(self) -> None:
        """Simula un atacante alterando un peso en memoria sin actualizar el hash SHA-256."""
        if self.regla_actual is None:
            return
        regla_en_memoria = self.repo_rules._rules[self.regla_actual.id]
        primer_attr = next(iter(regla_en_memoria.weights))
        regla_en_memoria.weights[primer_attr] = 999.0

        self._registrar_auditoria(
            "SIMULACIÓN ATAQUE: Peso alterado en memoria sin actualizar SHA-256."
        )
        self._cargar_regla_categoria()

    def _construir_panel_rates(self, parent: tk.Frame) -> None:
        """Construye la tarjeta visual conectada a RatesComponent."""
        card = ttk.Frame(parent, style=STYLE_CARD, padding=20)
        card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        ttk.Label(
            card,
            text="Rates Component - Moderación de Valoraciones",
            style=STYLE_TITLE,
        ).pack(anchor="w")
        ttk.Label(
            card,
            text="Solo lectura y eliminación restringida a alertas de IA Supervisión",
            style=STYLE_SUB,
        ).pack(anchor="w", pady=(0, 14))

        cols = ("id_corto", "nota", "estado", "ia", "detalle")
        self.tree_rates = ttk.Treeview(card, columns=cols, show="headings")
        self.tree_rates.heading("id_corto", text="ID")
        self.tree_rates.heading("nota", text="Media")
        self.tree_rates.heading("estado", text="Estado")
        self.tree_rates.heading("ia", text="Revisión IA")
        self.tree_rates.heading("detalle", text="Diagnóstico / Motivo")

        self.tree_rates.column("id_corto", width=75)
        self.tree_rates.column("nota", width=55, anchor="center")
        self.tree_rates.column("estado", width=85, anchor="center")
        self.tree_rates.column("ia", width=110, anchor="center")
        self.tree_rates.column("detalle", width=220)

        self.tree_rates.tag_configure("alerta_ia", background="#FEE2E2", foreground="#991B1B")
        self.tree_rates.tag_configure("legitima", background="#DCFCE7", foreground="#166534")
        self.tree_rates.tag_configure("descartada", background="#E2E8F0", foreground="#475569")

        self.tree_rates.pack(fill="both", expand=True, pady=(0, 14))

        btns = tk.Frame(card, bg="#FFFFFF")
        btns.pack(fill="x")

        tk.Button(
            btns,
            text="Eliminar Valoración (Solo Alerta IA)",
            bg="#DC2626",
            fg="#FFFFFF",
            activebackground="#B91C1C",
            relief="flat",
            font=(FONT_UI, 9, "bold"),
            padx=14,
            pady=6,
            command=self._eliminar_valoracion_seleccionada,
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            btns,
            text="Refrescar Tabla",
            bg="#0F172A",
            fg="#FFFFFF",
            relief="flat",
            font=(FONT_UI, 9),
            padx=14,
            pady=6,
            command=self._refrescar_tabla_rates,
        ).pack(side="left")

        self._refrescar_tabla_rates()

    def _refrescar_tabla_rates(self) -> None:
        """Consulta RatesComponent.get_rates() y actualiza la tabla visual."""
        for item in self.tree_rates.get_children():
            self.tree_rates.delete(item)
        self.map_rates_ui.clear()

        try:
            rates = self.rates_component.get_rates()
        except (ViolationError, PermissionError) as exc:
            self._registrar_auditoria(f"ACCESO DENEGADO en RatesComponent: {exc}")
            messagebox.showerror(
                "Acceso Denegado (Control de Sesión)",
                "No tienes una sesión administrativa activa para consultar valoraciones.",
            )
            return

        for rate in rates:
            iid = str(rate.id)
            self.map_rates_ui[iid] = rate

            if rate.status == RateStatus.DISCARDED:
                tag = "descartada"
                ia_txt = "Descartada"
                detalle = rate.discard_reason or "-"
            elif rate.flagged_by_ai:
                tag = "alerta_ia"
                ia_txt = "⚠ Notificada IA"
                detalle = rate.ai_reason or "Marcada como inapropiada por IA"
            else:
                tag = "legitima"
                ia_txt = "✔ Válida"
                detalle = "Sin anomalías (Protegida contra borrado)"

            self.tree_rates.insert(
                "",
                "end",
                iid=iid,
                values=(
                    f"{iid[:8]}...",
                    f"{rate.score:.1f}/5",
                    rate.status.value.upper(),
                    ia_txt,
                    detalle,
                ),
                tags=(tag,),
            )

    def _eliminar_valoracion_seleccionada(self) -> None:
        """Invoca RatesComponent.discard_rate() aplicando doble control (IA + Admin)."""
        seleccion = self.tree_rates.selection()
        if not seleccion:
            messagebox.showinfo(
                "Selección requerida", "Selecciona una valoración de la tabla."
            )
            return

        iid = seleccion[0]
        rate = self.map_rates_ui.get(iid)
        if rate is None:
            return

        motivo = simpledialog.askstring(
            "Confirmar Eliminación (Privilegios Mínimos)",
            "Indica el motivo administrativo de eliminación:",
            initialvalue="Confirmada infracción tras alerta de IA Supervisión",
        )
        if motivo is None:
            return

        try:
            eliminada = self.rates_component.discard_rate(rate.id, motivo)
            if eliminada:
                self._registrar_auditoria(
                    f"Valoración {str(rate.id)[:8]} eliminada tras alerta de IA."
                )
                self._refrescar_tabla_rates()
                messagebox.showinfo(
                    "Valoración Eliminada",
                    "La valoración marcada por la IA ha sido descartada correctamente.",
                )
            else:
                self._registrar_auditoria(
                    f"BLOQUEO PRIVILEGIOS MÍNIMOS: Intento de borrar valoración {str(rate.id)[:8]} sin alerta de IA."
                )
                messagebox.showwarning(
                    "Operación Bloqueada por Seguridad",
                    "No se puede eliminar esta valoración.\n\n"
                    "Motivo: No ha sido notificada previamente por IA Supervisión "
                    "(o ya estaba descartada). Esto evita el borrado arbitrario de opiniones legítimas.",
                )
        except (ViolationError, PermissionError) as exc:
            self._registrar_auditoria(f"CONTRATO VIOLADO en RatesComponent: {exc}")
            messagebox.showerror("Operación Rechazada por Contrato", str(exc))

    def _construir_statusbar(self) -> None:
        """Barra inferior que muestra en tiempo real los eventos de seguridad."""
        bar = tk.Frame(self, bg="#E2E8F0", height=30, padx=16)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        self.lbl_auditoria = tk.Label(
            bar,
            text="🛡 Auditoría activa",
            bg="#E2E8F0",
            fg="#1E293B",
            font=(FONT_UI, 9),
        )
        self.lbl_auditoria.pack(side="left", pady=4)

    def _registrar_auditoria(self, mensaje: str) -> None:
        """Actualiza la barra de auditoría con marca temporal."""
        hora = datetime.now().strftime("%H:%M:%S")
        self.lbl_auditoria.config(text=f"🛡 [{hora}] {mensaje}")

    def _alternar_sesion(self) -> None:
        """Permite simular el cierre/apertura de sesión para probar el control de acceso."""
        self.sesion_activa = not self.sesion_activa
        if self.sesion_activa:
            self.lbl_sesion.config(
                text=f"✔ Sesión Activa: {self.admin_session.admin_id} (Rol: {self.admin_session.role})",
                fg="#4ADE80",
            )
            self.btn_sesion.config(text="Simular Cierre Sesión")
            self._registrar_auditoria("Sesión administrativa restaurada.")
            self._refrescar_tabla_rates()
        else:
            self.lbl_sesion.config(
                text="✖ Sin Sesión Activa (Acceso Bloqueado)",
                fg="#F87171",
            )
            self.btn_sesion.config(text="Iniciar Sesión Admin")
            self._registrar_auditoria(
                "Sesión cerrada. Operaciones protegidas bloquearán el acceso."
            )

if __name__ == "__main__":
    app = BackofficeBeSoDemo()
    app.mainloop()
