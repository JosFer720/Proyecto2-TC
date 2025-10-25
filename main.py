import time
from typing import List, Dict, Set, Tuple, Optional
from collections import defaultdict
import json
import os

class Grammar:
    """Clase para representar una gramática libre de contexto"""
    
    def __init__(self):
        self.variables = set()
        self.terminals = set()
        self.rules = defaultdict(list)
        self.start_symbol = 'S'
    
    def add_rule(self, left: str, right: str):
        """Añade una regla a la gramática"""
        self.variables.add(left)
        self.rules[left].append(right)

    def finalize_symbols(self):
        rhs_tokens = set()

        for prods in self.rules.values():
            for prod in prods:
                rhs_tokens.update(prod.split())

        self.terminals = {t for t in rhs_tokens if t not in self.variables and t.islower()}
    
    def print_grammar(self):
        """Imprime la gramática de forma legible"""
        print("\n=== GRAMÁTICA ===")
        print(f"Variables: {sorted(self.variables)}")
        print(f"Terminales: {sorted(self.terminals)}")
        print("Reglas:")
        for var in sorted(self.rules.keys()):
            for production in self.rules[var]:
                print(f"  {var} → {production}")

    def save_to_file(self, filename: str):
        """Guarda la gramática en un archivo de texto"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"Start: {self.start_symbol}\n")
                f.write("Rules:\n")
                for var in sorted(self.rules.keys()):
                    productions = " | ".join(self.rules[var])
                    f.write(f"{var} -> {productions}\n")
            print(f"✓ Gramática guardada en: {filename}")
            return True
        except Exception as e:
            print(f"✗ Error al guardar: {e}")
            return False

    @classmethod
    def load_from_file(cls, filename: str) -> 'Grammar':
        """Carga una gramática desde un archivo de texto"""
        grammar = cls()
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            start_symbol_set = False
            
            for line in lines:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                # Leer símbolo inicial
                if line.startswith('Start:'):
                    grammar.start_symbol = line.split(':')[1].strip()
                    start_symbol_set = True
                    continue
                
                # Saltar línea de "Rules:"
                if line == 'Rules:':
                    continue
                
                # Leer reglas
                if '->' in line:
                    left, right = line.split('->')
                    left = left.strip()
                    
                    # Separar las producciones alternativas
                    productions = [p.strip() for p in right.split('|')]
                    
                    for prod in productions:
                        if prod:
                            grammar.add_rule(left, prod)
            
            # Si no se especificó símbolo inicial, usar el primero encontrado
            if not start_symbol_set and grammar.rules:
                grammar.start_symbol = next(iter(grammar.rules.keys()))
            
            grammar.finalize_symbols()
            print(f"✓ Gramática cargada desde: {filename}")
            return grammar
            
        except FileNotFoundError:
            print(f"✗ Archivo no encontrado: {filename}")
            return None
        except Exception as e:
            print(f"✗ Error al cargar: {e}")
            return None


class CNFConverter:
    """Convierte una gramática CFG a Forma Normal de Chomsky"""
    
    def __init__(self, grammar: Grammar):
        self.grammar = grammar
        self.new_var_counter = 0
        self.terminal_vars = {}
        
    def convert(self) -> Grammar:
        """Convierte la gramática a CNF siguiendo los pasos del algoritmo"""
        cnf = Grammar()
        cnf.variables = self.grammar.variables.copy()
        cnf.terminals = self.grammar.terminals.copy()
        cnf.start_symbol = self.grammar.start_symbol
        
        # Copiar las reglas originales
        for var, productions in self.grammar.rules.items():
            cnf.rules[var] = productions.copy()
        
        print("\n=== CONVERSIÓN A CNF ===")
        
        # Paso 1: Eliminar el símbolo inicial de las partes derechas
        self._eliminate_start_from_rhs(cnf)
        
        # Paso 2: Eliminar reglas unitarias
        self._eliminate_unit_rules(cnf)
        
        # Paso 3: Convertir a forma binaria
        self._convert_to_binary(cnf)
        
        # Paso 4: Reemplazar terminales en producciones no unitarias
        self._replace_terminals(cnf)
        
        return cnf
    
    def _eliminate_start_from_rhs(self, cnf: Grammar):
        """Elimina el símbolo inicial de las partes derechas"""
        start_appears = False
        for productions in cnf.rules.values():
            for prod in productions:
                if cnf.start_symbol in prod.split():
                    start_appears = True
                    break
        
        if start_appears:
            new_start = 'S0'
            cnf.variables.add(new_start)
            cnf.rules[new_start] = [cnf.start_symbol]
            cnf.start_symbol = new_start
            print(f"  Nuevo símbolo inicial: {new_start}")
    
    def _eliminate_unit_rules(self, cnf: Grammar):
        """Elimina las reglas unitarias (A → B)"""
        print("  Eliminando reglas unitarias...")
        changed = True
        while changed:
            changed = False
            new_rules = defaultdict(list)
            
            for var, productions in cnf.rules.items():
                for prod in productions:
                    tokens = prod.split()
                    # Si es una regla unitaria (A → B)
                    if len(tokens) == 1 and tokens[0] in cnf.variables:
                        # Reemplazar con las producciones de B
                        for b_prod in cnf.rules[tokens[0]]:
                            if b_prod not in new_rules[var]:
                                new_rules[var].append(b_prod)
                                changed = True
                    else:
                        if prod not in new_rules[var]:
                            new_rules[var].append(prod)
            
            cnf.rules = new_rules
    
    def _convert_to_binary(self, cnf: Grammar):
        """Convierte producciones con más de 2 símbolos a forma binaria"""
        print("  Convirtiendo a forma binaria...")
        new_rules = defaultdict(list)
        
        for A, prods in cnf.rules.items():
            for prod in prods:
                X = prod.split()
                if len(X) <= 2:
                    new_rules[A].append(prod)
                else:
                    z_prev = f'X{self.new_var_counter}'; self.new_var_counter += 1
                    cnf.variables.add(z_prev)
                    new_rules[A].append(f"{X[0]} {z_prev}")
                    for i in range(1, len(X)-2):
                        z_next = f'X{self.new_var_counter}'; self.new_var_counter += 1
                        cnf.variables.add(z_next)
                        new_rules[z_prev].append(f"{X[i]} {z_next}")
                        z_prev = z_next
                    new_rules[z_prev].append(f"{X[-2]} {X[-1]}")

        cnf.rules = new_rules
    
    def _replace_terminals(self, cnf: Grammar):
        """Reemplaza terminales en producciones no unitarias con nuevas variables"""
        print("  Reemplazando terminales en producciones no unitarias...")
        new_rules = defaultdict(list)
        
        for var, productions in cnf.rules.items():
            for prod in productions:
                tokens = prod.split()
                
                # Si es una producción unitaria terminal, mantenerla
                if len(tokens) == 1 and tokens[0] in cnf.terminals:
                    new_rules[var].append(prod)
                # Si tiene 2 símbolos
                elif len(tokens) == 2:
                    new_tokens = []
                    for token in tokens:
                        if token in cnf.terminals:
                            # Crear o reusar variable para el terminal
                            if token not in self.terminal_vars:
                                new_var = f'T{self.new_var_counter}'
                                self.new_var_counter += 1
                                self.terminal_vars[token] = new_var
                                cnf.variables.add(new_var)
                                new_rules[new_var].append(token)
                            new_tokens.append(self.terminal_vars[token])
                        else:
                            new_tokens.append(token)
                    new_rules[var].append(' '.join(new_tokens))
                else:
                    new_rules[var].append(prod)
        
        cnf.rules = new_rules


class CYKParser:
    """Implementación del algoritmo CYK para parsing"""
    
    def __init__(self, cnf_grammar: Grammar):
        self.grammar = cnf_grammar
        self.table = None
        self.parse_tree = None
        
    def parse(self, sentence: str) -> Tuple[bool, float]:
        """
        Parsea una oración usando el algoritmo CYK
        Retorna: (es_válida, tiempo_ejecución)
        """
        start_time = time.time()
        
        words = sentence.lower().split()
        n = len(words)
        
        # Inicializar la tabla CYK
        # table[i][j] contiene las variables que pueden derivar la subcadena desde i de longitud j+1
        self.table = [[set() for _ in range(n)] for _ in range(n)]
        
        print(f"\n=== PARSING: '{sentence}' ===")
        print(f"Palabras: {words}")
        
        # Llenar la diagonal principal (subcadenas de longitud 1)
        for i, word in enumerate(words):
            for var, productions in self.grammar.rules.items():
                if word in productions:
                    self.table[i][0].add(var)
            print(f"  Posición {i} ('{word}'): {self.table[i][0]}")
        
        # Llenar el resto de la tabla (subcadenas de longitud 2 a n)
        for length in range(2, n + 1):  # longitud de la subcadena
            for i in range(n - length + 1):  # posición inicial
                j = length - 1  # índice en la tabla
                
                # Probar todas las divisiones posibles
                for k in range(length - 1):  # punto de división
                    # Verificar si existe A → BC donde B deriva la parte izquierda y C la derecha
                    left_vars = self.table[i][k]
                    right_vars = self.table[i + k + 1][length - k - 2]
                    
                    for var, productions in self.grammar.rules.items():
                        for prod in productions:
                            tokens = prod.split()
                            if len(tokens) == 2:
                                if tokens[0] in left_vars and tokens[1] in right_vars:
                                    self.table[i][j].add(var)
                
                if self.table[i][j]:
                    print(f"  Subcadena [{i}:{i+length}] ('{' '.join(words[i:i+length])}'): {self.table[i][j]}")
        
        # Verificar si el símbolo inicial está en la celda superior
        is_valid = self.grammar.start_symbol in self.table[0][n-1] if n > 0 else False
        
        elapsed_time = time.time() - start_time
        
        # Construir el árbol de parseo si la oración es válida
        if is_valid:
            self.parse_tree = self._build_parse_tree(0, n-1, self.grammar.start_symbol, words)
        
        return is_valid, elapsed_time
    
    def _build_parse_tree(self, start: int, length_idx: int, symbol: str, words: List[str]) -> Dict:
        """Construye el árbol de parseo recursivamente"""
        if length_idx == 0:
            # Caso base: símbolo terminal
            return {
                'symbol': symbol,
                'children': [{'symbol': words[start], 'children': []}]
            }
        
        # Buscar una derivación válida para este símbolo
        for k in range(length_idx):
            left_vars = self.table[start][k]
            right_vars = self.table[start + k + 1][length_idx - k - 1]
            
            for prod in self.grammar.rules[symbol]:
                tokens = prod.split()
                if len(tokens) == 2:
                    if tokens[0] in left_vars and tokens[1] in right_vars:
                        # Encontramos una derivación válida
                        left_tree = self._build_parse_tree(start, k, tokens[0], words)
                        right_tree = self._build_parse_tree(start + k + 1, length_idx - k - 1, tokens[1], words)
                        
                        return {
                            'symbol': symbol,
                            'children': [left_tree, right_tree]
                        }
        
        return {'symbol': symbol, 'children': []}
    
    def print_parse_tree(self, node: Dict = None, indent: int = 0):
        """Imprime el árbol de parseo de forma legible"""
        if node is None:
            if self.parse_tree is None:
                print("No hay árbol de parseo disponible")
                return
            print("\n=== ÁRBOL DE PARSEO ===")
            node = self.parse_tree
        
        print("  " * indent + node['symbol'])
        for child in node.get('children', []):
            self.print_parse_tree(child, indent + 1)


def input_grammar() -> Grammar:
    """Permite al usuario ingresar una gramática"""
    grammar = Grammar()
    
    print("\n=== INGRESO DE GRAMÁTICA ===")
    print("Ingrese las reglas de producción (una por línea)")
    print("Formato: VARIABLE -> producción1 | producción2 | ...")
    print("Ejemplo: NP -> Det N | he | she")
    print("Escriba 'FIN' para terminar")
    print("-" * 50)
    
    while True:
        rule = input("Regla: ").strip()
        
        if rule.upper() == 'FIN':
            break
        
        if '->' not in rule:
            print("Error: Use el formato VARIABLE -> producción")
            continue
        
        left, right = rule.split('->')
        left = left.strip()
        
        # Separar las producciones alternativas
        productions = [p.strip() for p in right.split('|')]
        
        for prod in productions:
            if prod:
                grammar.add_rule(left, prod)
    
    # Establecer el símbolo inicial
    start = input("\nSímbolo inicial (default: S): ").strip()
    if start:
        grammar.start_symbol = start
    
    grammar.finalize_symbols()
    return grammar



def save_sentences_to_file(sentences: List[str], filename: str):
    """Guarda una lista de oraciones en un archivo"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            for sentence in sentences:
                f.write(sentence + '\n')
        print(f"✓ Oraciones guardadas en: {filename}")
    except Exception as e:
        print(f"✗ Error al guardar oraciones: {e}")


def load_sentences_from_file(filename: str) -> List[str]:
    """Carga una lista de oraciones desde un archivo"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            sentences = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        print(f"✓ Oraciones cargadas desde: {filename}")
        return sentences
    except FileNotFoundError:
        print(f"✗ Archivo no encontrado: {filename}")
        return []
    except Exception as e:
        print(f"✗ Error al cargar oraciones: {e}")
        return []


def main():
    print("=" * 60)
    print("ANALIZADOR CYK - GRAMÁTICAS LIBRES DE CONTEXTO")
    print("=" * 60)
    
    
    grammar = None
    
    # Opción para cargar gramática
    print("\n¿Cómo desea ingresar la gramática?")
    print("1. Ingresar manualmente")
    print("2. Cargar desde archivo")
    
    choice = input("Opción (1, 2): ").strip()
    

    if choice == '2':
        filename = input("Nombre del archivo de gramática (ej: gramatica.txt): ").strip()
        grammar = Grammar.load_from_file(filename)
        if grammar is None:
            print("Volviendo a menú principal...")
            return
    else:
        grammar = input_grammar()
    
    # Mostrar la gramática original
    grammar.print_grammar()
    
    # Opción para guardar gramática
    save_choice = input("\n¿Desea guardar esta gramática en un archivo? (s/n): ").strip().lower()
    if save_choice == 's':
        filename = input("Nombre del archivo (ej: mi_gramatica.txt): ").strip()
        grammar.save_to_file(filename)
    
    # Convertir a CNF
    converter = CNFConverter(grammar)
    cnf_grammar = converter.convert()
    
    print("\n=== GRAMÁTICA EN CNF ===")
    cnf_grammar.print_grammar()
    
    # Crear el parser
    parser = CYKParser(cnf_grammar)
    
    # Analizar oraciones
    print("\n" + "=" * 60)
    print("ANÁLISIS DE ORACIONES")
    print("=" * 60)
    
    print("\n¿Cómo desea ingresar las oraciones?")
    print("1. Ingresar manualmente")
    print("2. Cargar desde archivo")
    
    sentence_choice = input("Opción (1, 2): ").strip()
    
    sentences = []
    
    if sentence_choice == '2':
        filename = input("Nombre del archivo de oraciones (ej: oraciones.txt): ").strip()
        sentences = load_sentences_from_file(filename)
        if not sentences:
            print("No se pudieron cargar oraciones, volviendo a ingreso manual...")
            sentence_choice = '1'  
    if sentence_choice == '1' or not sentences:
        print("\nIngrese oraciones para analizar (escriba 'FIN' para terminar)")
        while True:
            sentence = input("\nOración: ").strip()
            
            if sentence.upper() == 'FIN':
                break
            
            if not sentence:
                continue
            
            sentences.append(sentence)
    
    # Opción para guardar las oraciones ingresadas
    if sentences:
        save_sentences = input("\n¿Desea guardar estas oraciones en un archivo? (s/n): ").strip().lower()
        if save_sentences == 's':
            filename = input("Nombre del archivo (ej: mis_oraciones.txt): ").strip()
            save_sentences_to_file(sentences, filename)
    
    # Procesar cada oración
    for i, sentence in enumerate(sentences, 1):
        print(f"\n{'='*50}")
        print(f"ORACIÓN {i}: '{sentence}'")
        print(f"{'='*50}")
        
        # Parsear la oración
        is_valid, elapsed_time = parser.parse(sentence)
        
        # Mostrar resultado
        print(f"\nRESULTADO: {'SÍ' if is_valid else 'NO'}")
        print(f"Tiempo de ejecución: {elapsed_time:.6f} segundos")
        
        if is_valid:
            print(f"La oración '{sentence}' PERTENECE al lenguaje")
            parser.print_parse_tree()
        else:
            print(f"La oración '{sentence}' NO PERTENECE al lenguaje")


if __name__ == "__main__":
    main()