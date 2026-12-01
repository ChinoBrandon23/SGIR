import subprocess
import os
import time

import rich
from rich.align import Align
from rich.console import Group
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.columns import Columns
from rich.prompt import Prompt

from models.compra import Compra, DetalleCompra
from models.insumo import Insumo
from models.marca import Marca
from models.proveedor import Proveedor
from models.tipo_insumo import TipoInsumo
from views.VistaBase import VistaBase
from views.clases_personalizadas.InputEmisor import InputEmisor


class VistaCompras(VistaBase):
    def __init__(self, console):
        super().__init__()
        self.console = console

        self.tabla_compras = Table(title="Compras")
        self.configurar_tabla_compras()

        self.tabla_detalles_menu = Table(title="Detalles")
        self.configurar_tabla_detalles_compra()

        self.input_menu_compras = InputEmisor()
        self.input_abrir_detalles = InputEmisor()
        self.input_menu_detalles = InputEmisor()
        self.input_menu_editar_compra = InputEmisor()
        self.input_menu_editar_insumo = InputEmisor()
        self.input_menu_filtros = InputEmisor()
        self.input_seleccionar_proveedor = InputEmisor()
        self.input_seleccionar_insumo = InputEmisor()
        self.input_seleccionar_marca = InputEmisor()
        self.input_seleccionar_tipo_insumo = InputEmisor()
        self.input_menu_sugerencias = InputEmisor()

        self.layout["contenido"].split_column(Layout(name="banda_pagina"), Layout(name="main"), Layout(name="opciones"))

        self.mostrar_todas_compras(0, 0)
        self.crear_banda_opciones_principal()

    def resetear_vista(self):
        self.layout["main"].unsplit()

        self.tabla_compras = Table(title="Compras")
        self.configurar_tabla_compras()
        self.tabla_detalles_menu = Table(title="Detalles")
        self.configurar_tabla_detalles_compra()

        self.crear_banda_opciones_principal()

    def mostrar_todas_compras(self, pag_actual, total_pag):
        self.resetear_vista()

        self.layout["main"].update(Align.center(self.tabla_compras, vertical="top"))
        self.mostrar_conteo_paginas(pag_actual, total_pag)

    def configurar_tabla_compras(self):
        columnas = ["#", "Fecha de creación", "Total bruto", "Proveedor"]

        for columna in columnas:
            self.tabla_compras.add_column(columna)

    def crear_elemento_tabla_compras(self, compra: Compra, idx_ui:int):
        self.tabla_compras.add_row(str(idx_ui), str(compra.fecha_creacion), f"${str(compra.total_bruto)}", compra.proveedor.nombre)

    def mostrar_detalles_compra(self, compra: Compra | None, lista_compras:list[DetalleCompra], pag_actual:int, pag_total:int, datos_editados, mapa_insumos):
        self.resetear_vista()

        self.mostrar_conteo_paginas(pag_actual, pag_total)

        self.layout["main"].split_column(Layout(name="panel_menu"), Layout(name="tabla_detalles_compra"))
        self.layout["panel_menu"].size = 6

        panel = Panel(renderable=f"[bold yellow]Compra #{compra.num if compra and compra.num != 0 else "-"}\n"
                                 f"[bold white]Fecha de creación:[/bold white] {compra.fecha_creacion if compra.fecha_creacion else ""}\n"
                                 f"{"[bold red]" if "total_bruto" in datos_editados else ""}"
                                 f"[bold white]Total bruto:[/bold white] {f"${compra.total_bruto}" if compra.total_bruto else ""}"
                                 f"{"[/bold red]" if "total_bruto" in datos_editados else ""}\n"
                                 f"{"[bold red]" if "proveedor" in datos_editados else ""}"
                                 f"[bold white]Proveedor:[/bold white] {compra.proveedor.nombre if compra.proveedor else ""}"
                                 f"{"[/bold red]" if "proveedor" in datos_editados else ""}"
                                 f"[/bold yellow]")

        panel.height = 6

        if compra and len(lista_compras):
            self.llenar_tabla_detalles_compra(lista_compras, mapa_insumos, datos_editados["insumos"])

        self.layout["panel_menu"].update(panel)
        self.layout["tabla_detalles_compra"].update(Align.center(self.tabla_detalles_menu, vertical="middle"))

    def configurar_tabla_detalles_compra(self):
        encabezados = ["#", "Insumo", "Marca", "Cantidad comprada", "Unidad de medida", "Monto unitario", "Importe", "Fecha de compra", "Caducidad"]

        self.tabla_detalles_menu.show_lines = True

        for col in encabezados:
            self.tabla_detalles_menu.add_column(col)

    def llenar_tabla_detalles_compra(self, lista_compras:list[DetalleCompra], mapa_idx, insumos_editados=None):
        for detalle_compra in lista_compras:
            num_insumo = detalle_compra.insumo.num

            idx_insumo = [item for item in mapa_idx if mapa_idx[item].insumo.num == num_insumo][0]

            if insumos_editados:
                # checa si un platillo que fue agregado al dict de edición está en la lista original de ingredientes,
                # lo que quiere decir que será editado, si es así entonces muestra el valor editado en vez del original
                valor_editado = next(filter(lambda x: x.insumo.num == num_insumo, insumos_editados), None)

                if valor_editado is not None:
                    # sobreescribe platillo editado (duplicado)
                    insumos_editados.remove(valor_editado)

                    self.tabla_detalles_menu.add_row(f"[bold red]{str(idx_insumo)}[/bold red]",
                                                    f"[bold red]{valor_editado.insumo.nombre}[/bold red]",
                                                    f"[bold red]{valor_editado.insumo.marca.nombre}[/bold red]",
                                                    f"[bold red]{str(valor_editado.cantidad_comprada)}[/bold red]",
                                                    f"[bold red]{valor_editado.unidad_medida}[/bold red]",
                                                    f"[bold red]${str(valor_editado.monto_unitario)}[/bold red]",
                                                    f"[bold red]${str(valor_editado.importe)}[/bold red]",
                                                    f"[bold red]{str(valor_editado.fecha_compra)}[/bold red]",
                                                    f"[bold red]{str(valor_editado.fecha_caducidad)}[/bold red]")

                    continue
            # Agrega los platillos ya existentes
            self.tabla_detalles_menu.add_row(str(idx_insumo),
                                             detalle_compra.insumo.nombre,
                                             detalle_compra.insumo.marca.nombre,
                                             str(detalle_compra.cantidad_comprada),
                                             detalle_compra.unidad_medida,
                                             f"${detalle_compra.monto_unitario}",
                                             f"${detalle_compra.importe}",
                                             str(detalle_compra.fecha_compra),
                                             str(detalle_compra.fecha_caducidad))

        if insumos_editados and len(insumos_editados) > 0:
            # agrega los platillos nuevos
            for detalle_compra in insumos_editados:
                idx_insumo = [item for item in mapa_idx if mapa_idx[item] == detalle_compra.insumo.num][0]

                self.tabla_detalles_menu.add_row(f"[bold red]{str(idx_insumo)}[/bold red]",
                                                    f"[bold red]{detalle_compra.insumo.nombre}[/bold red]",
                                                    f"[bold red]{detalle_compra.insumo.marca.nombre}[/bold red]",
                                                    f"[bold red]{str(detalle_compra.cantidad_comprada)}[/bold red]",
                                                    f"[bold red]{detalle_compra.unidad_medida}[/bold red]"
                                                    f"[bold red]#{detalle_compra.monto_unitario}[/bold red]",
                                                    f"[bold red]${str(detalle_compra.importe)}[/bold red]",
                                                    f"[bold red]{str(detalle_compra.fecha_compra)}[/bold red]",
                                                    f"[bold red]{str(detalle_compra.fecha_caducidad)}[/bold red]")

    def mostrar_sugerencia_orden_compra(self, lista_compras, pag_actual, pag_total):
        self.resetear_vista()

        self.mostrar_conteo_paginas(pag_actual, pag_total)

        self.layout["main"].split_column(Layout(name="panel_menu"), Layout(name="tabla_detalles_compra"))
        self.layout["panel_menu"].size = 6

        panel = Panel(renderable=f"[bold yellow]Sugerencia de compras[/bold yellow]")
        panel.height = 3

        tabla = Table(title="Lista de insumos")
        encabezados = ["Prioridad", "Insumo", "Tipo de insumo", "Cantidad en KG"]

        for col in encabezados:
            tabla.add_column(col)

        for sugerencia in lista_compras:
            tabla.add_row(str(sugerencia["prioridad"]), str(sugerencia["insumo"].nombre), str(sugerencia["insumo"].tipo_insumo.nombre), str(sugerencia["cantidad_sugerida"]))

        self.layout["panel_menu"].update(panel)
        self.layout["tabla_detalles_compra"].update(Align.center(tabla, vertical="middle"))

    def mostrar_prompt_sugerencia_orden_compra(self):
        self.refrescar_pantalla()
        self.input_menu_sugerencias.imprimir("Selecciona una opción o cambia de página [',' '.']",
                                         choices=["1", "2", ",", "."],
                                         show_choices=False)

        if self.input_menu_sugerencias.user_input == "," or self.input_menu_sugerencias.user_input == ".":
            self.mostrar_prompt_sugerencia_orden_compra()

    def mostrar_proveedores_disponibles(self, lista_proveedores:list[Proveedor], pag_actual, total_pag):
        columnas = ["#", "Nombre"]

        tabla = Table(title="Proveedores disponibles")

        self.mostrar_conteo_paginas(pag_actual, total_pag)
        consola_size = self.console.size[1]
        size_sin_prompt = consola_size - 6

        lineas_disp = size_sin_prompt - 18

        if pag_actual == 1:
            idx_ui = 0
        else:
            idx_ui = (pag_actual - 1) * lineas_disp

        for col in columnas:
            tabla.add_column(col)

        for i in range(len(lista_proveedores)):
            idx_ui += 1
            tabla.add_row(str(idx_ui), lista_proveedores[i].nombre)

        try:
            self.layout["tabla_detalles_compra"].update(Align.center(tabla, vertical="middle"))
        except KeyError:
            self.layout["main"].split_column(Layout(name="tabla_detalles_compra"))
            self.layout["tabla_detalles_compra"].update(Align.center(tabla, vertical="middle"))

    def mostrar_insumos_disponibles(self, lista_insumos:list[Insumo], pag_actual, total_pag):
        columnas = ["#", "Nombre", "Marca"]

        tabla = Table(title="Insumos disponibles")

        for col in columnas:
            tabla.add_column(col)

        self.mostrar_conteo_paginas(pag_actual, total_pag)
        consola_size = self.console.size[1]
        size_sin_prompt = consola_size - 6

        lineas_disp = size_sin_prompt - 18

        if pag_actual == 1:
            idx_ui = 0
        else:
            idx_ui = (pag_actual - 1) * lineas_disp

        if len(lista_insumos):
            for i in range(len(lista_insumos)):
                idx_ui += 1
                tabla.add_row(str(idx_ui), lista_insumos[i].nombre, lista_insumos[i].marca.nombre)
        else:
            tabla.add_row(" " * 10, " " * 10, " " * 10)

        self.layout["tabla_detalles_compra"].update(Align.center(tabla, vertical="middle"))

    def mostrar_marcas_disponibles(self, lista_marcas:list[Marca], pag_actual, total_pag):
        columnas = ["#", "Nombre"]

        tabla = Table(title="Marcas disponibles")

        for col in columnas:
            tabla.add_column(col)

        self.mostrar_conteo_paginas(pag_actual, total_pag)
        consola_size = self.console.size[1]
        size_sin_prompt = consola_size - 6

        lineas_disp = size_sin_prompt - 18

        if pag_actual == 1:
            idx_ui = 0
        else:
            idx_ui = (pag_actual - 1) * lineas_disp

        if len(lista_marcas):
            for i in range(len(lista_marcas)):
                idx_ui += 1
                tabla.add_row(str(idx_ui), lista_marcas[i].nombre)
        else:
            tabla.add_row(" " * 10, " " * 10)

        self.layout["tabla_detalles_compra"].update(Align.center(tabla, vertical="middle"))

    def mostrar_tipos_insumo_disponibles(self, lista_tipos:list[TipoInsumo], pag_actual, total_pag):
        columnas = ["#", "Nombre"]

        tabla = Table(title="Tipos de insumo disponibles")

        for col in columnas:
            tabla.add_column(col)

        self.mostrar_conteo_paginas(pag_actual, total_pag)
        consola_size = self.console.size[1]
        size_sin_prompt = consola_size - 6

        lineas_disp = size_sin_prompt - 18

        if pag_actual == 1:
            idx_ui = 0
        else:
            idx_ui = (pag_actual - 1) * lineas_disp

        if len(lista_tipos):
            for i in range(len(lista_tipos)):
                idx_ui += 1
                tabla.add_row(str(idx_ui), lista_tipos[i].nombre)
        else:
            tabla.add_row(" " * 10, " " * 10)

        self.layout["tabla_detalles_compra"].update(Align.center(tabla, vertical="middle"))

    def mostrar_crear_registro_compra(self, compra: Compra | None, insumo_idx):
        self.mostrar_conteo_paginas(1, 1)
        self.resetear_vista()

        self.layout["main"].split_column(Layout(name="panel_menu"), Layout(name="tabla_detalles_compra"))

        self.layout["panel_menu"].size = 6

        panel = Panel(renderable=f"[bold yellow]Compra {f"#{compra.num}" if compra and compra.num != 0 else "#-"}\n"
                                 f"Fecha de creación: {compra.fecha_creacion if compra else ""}\n"
                                 f"Total bruto: {f"${compra.total_bruto}" if compra else ""}\n"
                                 f"Proveedor: {compra.proveedor.nombre if compra and compra.proveedor else ""}[/bold yellow]")

        panel.height = 6

        if compra:
            if len(compra.lista_compras):
                self.llenar_tabla_detalles_compra(compra.lista_compras, insumo_idx)

        self.layout["panel_menu"].update(panel)
        self.layout["tabla_detalles_compra"].update(Align.center(self.tabla_detalles_menu, vertical="middle"))

    def crear_banda_opciones_principal(self):
        opciones_columna = Columns()
        opciones = ["[bold yellow]Opciones:[/bold yellow]",
                    "[1] Ver detalles de compra",
                    "[2] Registrar compra",
                    "[3] Búsqueda avanzada",
                    "[4] Sugerencias de compra",
                    "[M] Volver al menú"]

        opciones_columna.expand = True

        self.layout["opciones"].size = 1

        for opcion in opciones:
            opciones_columna.add_renderable(opcion)

        self.layout["opciones"].update(opciones_columna)

    def crear_banda_opciones_detalles(self):
        opciones_columna = Columns()
        opciones = ["[bold yellow]Opciones:[/bold yellow]",
                    "[1] Volver a compras",
                    "[2] Editar compra",
                    "[3] Eliminar compra",
                    "[M] Volver al menú"]

        opciones_columna.expand = True

        self.layout["opciones"].size = 1

        for opcion in opciones:
            opciones_columna.add_renderable(opcion)

        self.layout["opciones"].update(opciones_columna)

    def crear_banda_opciones_detalles_edicion_des(self):
        opciones_columna = Columns()
        opciones = ["[bold yellow]Opciones:[/bold yellow]",
                    "[1] Volver a compras",
                    "[M] Volver al menú"]

        opciones_columna.expand = True

        self.layout["opciones"].size = 1

        for opcion in opciones:
            opciones_columna.add_renderable(opcion)

        self.layout["opciones"].update(opciones_columna)

    def crear_banda_opciones_busqueda_av(self):
        opciones_columna = Columns()
        opciones = ["[bold yellow]Opciones:[/bold yellow]",
                    "[1] Por fecha",
                    "[2] Por proveedor",
                    "[3] Mostrar todo",
                    "[4] Volver"]

        opciones_columna.expand = True

        self.layout["opciones"].size = 1

        for opcion in opciones:
            opciones_columna.add_renderable(opcion)

        self.layout["opciones"].update(opciones_columna)

    def crear_banda_opciones_sugerencia_compras(self):
        opciones_columna = Columns()
        opciones = ["[bold yellow]Opciones:[/bold yellow]",
                    "[1] Guardar como PDF",
                    "[2] Volver a compras"]

        opciones_columna.expand = True

        self.layout["opciones"].size = 1

        for opcion in opciones:
            opciones_columna.add_renderable(opcion)

        self.layout["opciones"].update(opciones_columna)

    def crear_banda_opciones_editar(self):
        opciones_columna = Columns()

        opciones = ["[bold yellow]Opciones:[/bold yellow]",
                    "[1] Editar proveedor",
                    "[2] Agregar insumo",
                    "[3] Editar insumo",
                    "[4] Remover insumo",
                    "[5] Guardar",
                    "[6] Cancelar",
                    "[M] Volver al menú"]

        opciones_columna.expand = True

        self.layout["opciones"].size = 1

        for opcion in opciones:
            opciones_columna.add_renderable(opcion)

        self.layout["opciones"].update(Group(opciones_columna))

    def crear_banda_opciones_editar_insumos(self):
        opciones_columna = Columns()
        opciones = ["[bold yellow]Opciones:[/bold yellow]",
                    "[1] Editar cantidad comprada",
                    "[2] Editar unidad de medida",
                    "[3] Editar monto unitario",
                    "[4] Editar fecha de compra",
                    "[5] Editar caducidad",
                    "[6] Volver"]

        opciones_columna.expand = True
        self.layout["opciones"].size = 1

        for opcion in opciones:
            opciones_columna.add_renderable(opcion)

        self.layout["opciones"].update(opciones_columna)

    def mostrar_menu_compras_prompt(self):
        self.refrescar_pantalla()
        self.input_menu_compras.imprimir("Selecciona una opción o cambia de página [',' '.']",
                                         choices=["1", "2", "3", "4", "m", ",", "."],
                                         show_choices=False)

        if self.input_menu_compras.user_input is None or self.input_menu_compras.user_input == "," or self.input_menu_compras.user_input == ".":
            self.mostrar_menu_compras_prompt()

    def mostrar_abrir_detalles_prompt(self, lista_compras: list[Compra]):
        self.refrescar_pantalla()
        self.input_abrir_detalles.imprimir("Ingresa el índice de la compra a mostrar",
                                           choices=[str(idx+1) for idx in range(len(lista_compras))],
                                           show_choices=False)

        if self.input_abrir_detalles.user_input is None:
            self.mostrar_abrir_detalles_prompt(lista_compras)

    def mostrar_opciones_busqueda_av_prompt(self):
        self.refrescar_pantalla()
        self.input_menu_filtros.imprimir("Selecciona una opción o cambia de página [',' '.']",
                                         choices=["1", "2", "3", "4", ",", "."],
                                         show_choices=False)

        if self.input_menu_filtros.user_input is None or self.input_menu_filtros.user_input == "," or self.input_menu_filtros.user_input == ".":
            self.mostrar_opciones_busqueda_av_prompt()

    def mostrar_opciones_detalles_prompt(self):
        self.refrescar_pantalla()
        self.input_menu_detalles.imprimir("Selecciona una opción o cambia de página [',' '.']",
                                          choices=["1", "2", "3", "m", ",", "."],
                                          show_choices=False)

        if self.input_menu_detalles.user_input is None or self.input_menu_detalles.user_input == "," or self.input_menu_detalles.user_input == ".":
            self.mostrar_opciones_detalles_prompt()

    def mostrar_opciones_detalles_edicion_des_prompt(self):
        self.refrescar_pantalla()
        self.input_menu_detalles.imprimir("Selecciona una opción o cambia de página [',' '.']",
                                          choices=["1", "m", ",", "."],
                                          show_choices=False)

        if self.input_menu_detalles.user_input is None or self.input_menu_detalles.user_input == "," or self.input_menu_detalles.user_input == ".":
            self.mostrar_opciones_detalles_prompt()

    def mostrar_prompt_eliminar_compra_prompt(self):
        self.refrescar_pantalla()
        confirmacion = Prompt.ask("[bold red]¡Atención! estás a punto de eliminar esta compra, confirma para continuar[/bold red]",
                                  choices=["S","N"])

        if confirmacion == "S":
            return True

        return False

    def mostrar_opciones_editar_prompt(self):
        self.refrescar_pantalla()
        self.input_menu_editar_compra.imprimir("Selecciona una opción o cambia de página [',' '.']",
                                               choices=["1", "2", "3", "4", "5", "6", "m", ",", "."],
                                               show_choices=False)

        if self.input_menu_editar_compra.user_input is None or self.input_menu_editar_compra.user_input == "," or self.input_menu_editar_compra.user_input == ".":
            self.mostrar_opciones_editar_prompt()

    def mostrar_editar_fecha_creacion_prompt(self):
        self.refrescar_pantalla()
        info = Prompt.ask("[bold yellow]Ingresa la nueva fecha de creación de la compra en el siguiente formato[/bold yellow]: [[bold green]dd-mm-yyyy[/bold green]]")

        if len(info) > 0:
            confirmacion = Prompt.ask(f"[bold yellow]Confirmar nueva fecha de creación[/bold yellow] "
                                      f"[italic white]{info}[/italic white]", choices=["S", "N"])
            if confirmacion == "S":
                return info
            else:
                return None
        else:
            self.mostrar_editar_fecha_creacion_prompt()

    def mostrar_editar_total_bruto_prompt(self):
        self.refrescar_pantalla()
        total = Prompt.ask("[bold yellow]Ingresa el nuevo total bruto[/bold yellow]")

        if len(total):
            confirmacion = Prompt.ask(f"[bold yellow]Confirmar nuevo total bruto de ${total}", choices=["S", "N"])

            if confirmacion == "S":
                return total

            return None
        else:
            self.mostrar_editar_total_bruto_prompt()

    def mostrar_editar_proveedor_prompt(self, opciones):
        opciones.append("0")
        opciones.append(",")
        opciones.append(".")

        prov = ""

        while len(prov) == 0 or prov == "," or prov == ".":
            self.refrescar_pantalla()
            prov = self.input_seleccionar_proveedor.imprimir(f"[bold yellow]Selecciona uno de los proveedores disponibles o cambia de página [',' '.'] o ingresa 0 para crear un proveedor",
                              choices=opciones,
                              show_choices=False)

        if prov == "0":
            return prov

        confirmacion = Prompt.ask("[bold yellow]Confirmar cambio de proveedor[/bold yellow]", choices=["S", "N"])

        if confirmacion == "S":
            return prov

        return None

    def mostrar_crear_proveedor_prompt(self):
        proveedor = ""

        while len(proveedor) == 0:
            self.refrescar_pantalla()
            proveedor = Prompt.ask("[bold yellow]Ingresa el nombre del nuevo proveedor[/bold yellow]")

        confirmacion = Prompt.ask(
            f"[bold yellow]Confirma el nombre del nuevo proveedor: [italic white]{proveedor}[/italic white][/bold yellow]",
            choices=["S", "N"])

        if confirmacion == "S":
            return proveedor
        return None

    def mostrar_editar_insumos_menu_prompt(self):
        self.refrescar_pantalla()
        self.input_menu_editar_insumo.imprimir("Selecciona una opción o cambia de página [',' '.']",
                                               choices=["1","2","3","4","5","6", ",", "."], show_choices=False)
        if self.input_menu_editar_insumo.user_input is None or self.input_menu_editar_insumo.user_input == "," or self.input_menu_editar_insumo.user_input == ".":
            self.mostrar_editar_insumos_menu_prompt()

    def mostrar_seleccionar_insumo_prompt(self, opciones):
        opciones.append("0")
        opciones.append(",")
        opciones.append(".")

        num_insumo = ""

        while num_insumo is None or len(num_insumo) == 0 or num_insumo == "," or num_insumo == ".":
            self.refrescar_pantalla()
            num_insumo = self.input_seleccionar_insumo.imprimir("[bold yellow]Selecciona uno de los insumos de la lista o cambia de página [',' '.']  o ingresa 0 para crear uno[/bold yellow]",
                                    choices=opciones,
                                    show_choices=False)

        if num_insumo == "0":
            return num_insumo

        if len(num_insumo):
            confirmacion = Prompt.ask("[bold yellow]Confirmar agregar insumo[/bold yellow]",
                                      choices=["S","N"])

            if confirmacion == "S":
                return num_insumo
            else:
                return None
        else:
            self.mostrar_seleccionar_insumo_prompt(opciones)

    def mostrar_agregar_insumo_fecha_cad_prompt(self):
        fecha_caducidad = ""

        while len(fecha_caducidad) == 0:
            self.refrescar_pantalla()
            fecha_caducidad = Prompt.ask("[bold yellow]Ingresa la fecha de caducidad del insumo en el siguiente formato: [[bold green]dd-mm-yyyy[/bold green]][/bold yellow]")

            if len(fecha_caducidad):
                confirmacion = Prompt.ask(
                    f"[bold yellow]Confirma fecha de caducidad: [italic white]{fecha_caducidad}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    break
                else:
                    fecha_caducidad = ""

        return fecha_caducidad

    def mostrar_agregar_insumo_monto_prompt(self):
        monto_unitario = ""

        while len(monto_unitario) == 0:
            self.refrescar_pantalla()
            monto_unitario = Prompt.ask("[bold yellow]Ingresa el monto unitario del insumo[/bold yellow]")

            if len(monto_unitario):
                confirmacion = Prompt.ask(f"[bold yellow]Confirma monto unitario: [italic white]{monto_unitario}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    break
                else:
                    monto_unitario = ""

        return monto_unitario

    def mostrar_agregar_insumo_unidad_prompt(self):
        unidad_medida = ""

        while len(unidad_medida) == 0:
            self.refrescar_pantalla()
            from utils.conversor_unidades import ConversorUnidades
            unidad_medida = Prompt.ask(f"[bold yellow]Ingresa la unidad de medida para la cantidad del insumo.\nDisponibles ->[/bold yellow] [bold green]kg / g / l / ml [/bold green]")

            if len(unidad_medida):
                confirmacion = Prompt.ask(
                    f"[bold yellow]Confirma cantidad: [italic white]{unidad_medida}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    break
                else:
                    unidad_medida = ""

        return unidad_medida

    def mostrar_agregar_insumo_cantidad_com_prompt(self):
        cantidad = ""

        while len(cantidad) == 0:
            self.refrescar_pantalla()
            cantidad = Prompt.ask("[bold yellow]Ingresa la cantidad (sin unidad de medida) comprada del insumo[/bold yellow]")

            if len(cantidad):
                confirmacion = Prompt.ask(
                    f"[bold yellow]Confirma cantidad: [italic white]{cantidad}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    break
                else:
                    cantidad = ""

        return cantidad

    def mostrar_agregar_insumo_fecha_com_prompt(self):
        fecha_compra = ""

        while len(fecha_compra) == 0:
            self.refrescar_pantalla()
            fecha_compra = Prompt.ask("[bold yellow]Ingresa la fecha de compra del insumo en el siguiente formato: [[bold green]dd-mm-yyyy[/bold green]][/bold yellow]")

            if len(fecha_compra):
                confirmacion = Prompt.ask(
                    f"[bold yellow]Confirma fecha de compra: [italic white]{fecha_compra}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    break
                else:
                    fecha_compra = ""

        return fecha_compra

    def mostrar_crear_insumo_nombre_prompt(self):
        nombre = ""

        while len(nombre) == 0:
            self.refrescar_pantalla()
            nombre = Prompt.ask("[bold yellow]Ingresa el nombre del nuevo insumo. Utiliza un nombre genérico[/bold yellow]")
            if len(nombre) > 0:
                confirmacion = Prompt.ask(f"[bold yellow]Confirmar nombre del insumo: [italic white]{nombre}[/italic white]", choices=["S", "N"])

                if confirmacion == "S":
                    break
                else:
                    nombre = ""

        return nombre

    def mostrar_crear_insumo_umbral_prompt(self):
        umbral = ""

        while len(umbral) == 0:
            self.refrescar_pantalla()
            umbral = Prompt.ask("[bold yellow]Ingresa el umbral (sin unidad de medida) para este insumo[/bold yellow]")

            if len(umbral) > 0:
                confirmacion = Prompt.ask(f"[bold yellow]Confirmar umbral del insumo: [italic white]{umbral} unidades[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    break
                else:
                    umbral = ""

        return umbral

    def mostrar_seleccionar_marca_prompt(self, opciones):
        opciones.append("0")
        opciones.append(",")
        opciones.append(".")

        marca_num = ""

        while len(marca_num) == 0 or marca_num == "," or marca_num == ".":
            self.refrescar_pantalla()
            marca_num = self.input_seleccionar_marca.imprimir("[bold yellow]Selecciona la marca de entre las opciones disponibles o cambia de página [',' '.'] o presiona 0 para registrar una nueva",
                                   choices=opciones,
                                   show_choices=False)

            if not len(marca_num) == 0 and not marca_num == "," and not marca_num == ".":
                confirmacion = Prompt.ask(f"[bold yellow]Confirmar selección de marca[/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    return marca_num
                else:
                    marca_nom = ""

    def mostrar_crear_marca_prompt(self):
        marca_nom = ""

        while len(marca_nom) == 0:
            self.refrescar_pantalla()
            marca_nom = Prompt.ask("[bold yellow]Ingresa el nombre de la nueva marca[/bold yellow]")

            confirmacion = Prompt.ask(f"[bold yellow]Confirmar nombre de la nueva marca: [italic white]{marca_nom}[/italic white][/bold yellow]", choices=["S", "N"])

            if confirmacion == "S":
                return marca_nom
            else:
                marca_nom = ""

    def mostrar_seleccionar_tipo_insumo_prompt(self, opciones):
        opciones.append("0")
        opciones.append(".")
        opciones.append(",")

        tipo_ins = ""

        while len(tipo_ins) == 0 or tipo_ins == "," or tipo_ins == ".":
            self.refrescar_pantalla()
            tipo_ins = self.input_seleccionar_tipo_insumo.imprimir("[bold yellow]Selecciona el tipo de insumo de entre las opciones o cambia de página [',' '.'] o presiona 0 para crear un nuevo tipo[/bold yellow]",
                                  choices=opciones,
                                  show_choices=False)

            if not len(tipo_ins) == 0 and not tipo_ins == "," and not tipo_ins == ".":
                confirmacion = Prompt.ask(f"[bold yellow]Confirmar selección de tipo de insumo[bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    return tipo_ins
                else:
                    tipo_ins = ""

    def mostrar_crear_tipo_insumo_prompt(self):
        tipo_nombre = ""

        while len(tipo_nombre) == 0:
            self.refrescar_pantalla()
            tipo_nombre = Prompt.ask("[bold yellow]Ingresa el nombre del nuevo tipo de insumo[/bold yellow]")

            confirmacion = Prompt.ask(f"[bold yellow]Confirmar crear nuevo tipo de insumo: [italic white]{tipo_nombre}[/italic white][/bold yellow]", choices=["S", "N"])

            if confirmacion == "S":
                return tipo_nombre
            else:
                tipo_nombre = ""

    def mostrar_editar_insumo_prompt(self, opciones):
        self.refrescar_pantalla()
        if len(opciones) == 0:
            rich.print("[bold green]La compra actual no tiene insumos que editar, volviendo al menú anterior...[/bold green]")
            time.sleep(5)

            return None

        num_insumo = Prompt.ask("[bold yellow]Selecciona el insumo a modificar[/bold yellow]",
                               choices=opciones,
                               show_choices=False)

        if len(num_insumo):
            return num_insumo
        else:
            self.refrescar_pantalla()
            self.mostrar_editar_insumo_prompt(opciones)

    def mostrar_remover_insumo_prompt(self, opciones):
        if len(opciones) == 0:
            rich.print("[bold green]La compra actual no tiene insumos que remover, volviendo al menú anterior...[/bold green]")
            time.sleep(5)
            return None

        num_insumo = Prompt.ask("[bold yellow]Ingresa el número del insumo a remover[/bold yellow]", choices=opciones, show_choices=False)
        confirmacion = Prompt.ask(f"[bold yellow]Confirmar borrar insumo [italic white]#{num_insumo}[/italic white][/bold yellow]", choices=["S", "N"])

        if confirmacion == "S":
            return num_insumo

        return None

    def mostrar_editar_cantidad_insumo_prompt(self, opciones):
        if len(opciones) == 0:
            rich.print("[bold green]La compra actual no tiene insumos que editar, volviendo al menú anterior...[/bold green]")
            time.sleep(5)
            return None, None

        cantidad = ""

        num_ins = Prompt.ask("[bold yellow]Ingresa el índice del insumo a editar[/bold yellow]",
                                 choices=opciones,
                                 show_choices=False)

        while len(cantidad) == 0:
            self.refrescar_pantalla()
            cantidad = Prompt.ask("[bold yellow]Ingresa la nueva cantidad (sin unidad de medida) comprada para este insumo[/bold yellow]")

            if len(cantidad):
                confirmacion = Prompt.ask(f"[bold yellow]Confirma la nueva cantidad: [italic white]{cantidad}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    return num_ins, cantidad
                else:
                    return None, None

    def mostrar_editar_unidad_medida_prompt(self, opciones):
        if len(opciones) == 0:
            rich.print("[bold green]La compra actual no tiene insumos que editar, volviendo al menú anterior...[/bold green]")
            time.sleep(5)
            return None, None

        unidad_m = ""

        num_ins = Prompt.ask("[bold yellow]Ingresa el índice del insumo a editar[/bold yellow]",
                                 choices=opciones,
                                 show_choices=False)

        while len(unidad_m) == 0:
            self.refrescar_pantalla()
            unidad_m = Prompt.ask("[bold yellow]Ingresa la nueva unidad de medida para este insumo[/bold yellow]")

            if len(unidad_m):
                confirmacion = Prompt.ask(f"[bold yellow]Confirma la nueva unidad de medida: [italic white]{unidad_m}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    return num_ins, unidad_m
                else:
                    return None, None

    def mostrar_editar_monto_unitario_prompt(self, opciones):
        if len(opciones) == 0:
            rich.print("[bold green]La compra actual no tiene insumos que editar, volviendo al menú anterior...[/bold green]")
            time.sleep(5)
            return None, None

        monto = ""

        num_ins = Prompt.ask("[bold yellow]Ingresa el índice del insumo a editar[/bold yellow]",
                             choices=opciones,
                             show_choices=False)

        while len(monto) == 0:
            self.refrescar_pantalla()
            monto = Prompt.ask("[bold yellow]Ingresa el nuevo monto unitario[/bold yellow]")

            if len(monto):
                confirmacion = Prompt.ask(f"[bold yellow]Confirma el nuevo monto: [italic white]{monto}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    return num_ins, monto
                else:
                    return None, None

    def mostrar_editar_fecha_compra_prompt(self, opciones):
        if len(opciones) == 0:
            rich.print("[bold green]La compra actual no tiene insumos que editar, volviendo al menú anterior...[/bold green]")
            time.sleep(5)
            return None, None

        fecha = ""

        num_ins = Prompt.ask("[bold yellow]Ingresa el índice del insumo a editar[/bold yellow]",
                             choices=opciones,
                             show_choices=False)

        while len(fecha) == 0:
            self.refrescar_pantalla()
            fecha = Prompt.ask("[bold yellow]Ingresa la nueva fecha de compra para este insumo en el siguiente formato: [[bold green]dd-mm-yyyy[/bold green]][/bold yellow][/bold yellow]")

            if len(fecha):
                confirmacion = Prompt.ask(f"[bold yellow]Confirma la fecha de compra: [italic white]{fecha}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    return num_ins, fecha
                else:
                    return None, None

    def mostrar_editar_fecha_caducidad_prompt(self, opciones):
        if len(opciones) == 0:
            rich.print("[bold green]La compra actual no tiene insumos que editar, volviendo al menú anterior...[/bold green]")
            time.sleep(5)
            return None, None

        fecha = ""

        num_ins = Prompt.ask("[bold yellow]Ingresa el índice del insumo a editar[/bold yellow]",
                             choices=opciones,
                             show_choices=False)

        while len(fecha) == 0:
            self.refrescar_pantalla()
            fecha = Prompt.ask("[bold yellow]Ingresa la nueva fecha de compra para este insumo en el siguiente formato: [[bold green]dd-mm-yyyy[/bold green]][/bold yellow]")

            if len(fecha):
                confirmacion = Prompt.ask(f"[bold yellow]Confirma la fecha de compra: [italic white]{fecha}[/italic white][/bold yellow]", choices=["S", "N"])

                if confirmacion == "S":
                    return num_ins, fecha
                else:
                    return None, None

    def mostrar_buscar_por_fecha_prompt(self):
        fecha = ""

        while len(fecha) == 0:
            self.refrescar_pantalla()
            fecha = Prompt.ask("[bold yellow]Ingresa la fecha a buscar en el siguiente formato: [[bold green]dd-mm-yyyy[/bold green]][/bold yellow]")

        return fecha

    def mostrar_buscar_por_proveedor(self, opciones):
        opciones.append(",")
        opciones.append(".")
        prov_num = ""

        while len(prov_num) == 0 or prov_num == "," or prov_num == ".":
            self.refrescar_pantalla()
            prov_num = self.input_seleccionar_proveedor.imprimir("Selecciona el proveedor a buscar", choices=opciones, show_choices=False)

        return prov_num

    def mostrar_prompt_registrar_compra(self, opciones):
        opciones.append(".")
        opciones.append(",")
        opciones.append("0")
        proveedor = ""

        while not proveedor or len(proveedor) == 0 or proveedor == "," or proveedor == ".":
            self.refrescar_pantalla()
            proveedor = self.input_seleccionar_proveedor.imprimir("Para comenzar, ingresa el índice del proveedor de la compra o 0 para registrar uno nuevo", choices=opciones)

            if len(proveedor) == 0:
                return proveedor

        return proveedor

    def mostrar_conteo_paginas(self, pag_actual, pag_total):
        paginas_columna = Columns()
        paginas = f"[bold magenta]Página {pag_actual}/{pag_total}[/bold magenta]"

        paginas_columna.expand = True
        self.layout["banda_pagina"].size = 1
        paginas_columna.add_renderable(Align.center(paginas))

        self.layout["banda_pagina"].update(paginas_columna)

    def mostrar_mensaje_no_pagina_anterior(self):
        rich.print("[bold green]Error: no hay página anterior")
        time.sleep(2)

    def mostrar_mensaje_no_pagina_siguiente(self):
        rich.print("[bold green]Error: no hay página siguiente")
        time.sleep(2)

    def mostrar_mensaje_no_resultados_busqueda_av(self):
        rich.print("[bold blue]Aviso: No se encontraron resultados para la búsqueda realizada, volviendo a al menú anterior...[/bold blue]")
        time.sleep(3)

    def mostrar_mensaje_nombre_duplicado(self):
        rich.print("[bold red]Error: El nombre ingresado ya existe, intenta de nuevo.[/bold red]")
        time.sleep(3)

    def mostrar_mensaje_error_validacion(self, error:str):
        rich.print(f"[bold red]{error}[/bold red]")
        time.sleep(3)

    def mostrar_mensaje_solucionar_insumo_duplicado(self):
        self.refrescar_pantalla()
        respuesta = Prompt.ask("[bold blue]Para utilizar el insumo existente presione 'S', para cancelar la operación presione 'N'[/bold blue]", choices=["S", "N"], show_choices=False)
        return respuesta

    def mostrar_mensaje_sugerencia_no_elementos(self):
        self.refrescar_pantalla()
        rich.print("[bold blue]Aviso: Actualmente no hay sugerencias de compra, volviendo al menú anterior...[/bold blue]")
        time.sleep(3)

    def mostrar_mensaje_pdf_guardado(self):
        self.refrescar_pantalla()
        rich.print("[bold yellow]Lista de compras guardada con éxito en folder documentos[/bold yellow]")
        time.sleep(3)

    def mostrar_mensaje_pdf_error_guardado(self):
        self.refrescar_pantalla()
        rich.print("[bold red]Error: La lista de compra no se ha podido guardar[/bold red]")
        time.sleep(3)

    def refrescar_pantalla(self):
        try:
            subprocess.run('cls' if os.name == 'nt' else 'clear')
        except FileNotFoundError:
            print(chr(27) + "[2J")
        self.console.print(self.layout, justify="center")
