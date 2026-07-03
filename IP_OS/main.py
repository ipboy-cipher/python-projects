import random as r
from DataBase import DataBase


def ia():
	
	print("\n==========MENU IA==========")
		
	print("\n❝ Olá ! posso ajudar?❞ digita \"sair\" para voltar ")
	
	while True:
	
		pergunta = input(" EU :").lower().strip()
			
		if pergunta in DataBase:
			print("\nIA :",r.choice(DataBase[pergunta]))
					
		elif pergunta == "sair":
			return
				
		else:
			 print("\nAinda estou em desenvolvimento...tem outra pergunta?")
    			
    			






class ContaBancaria:

    def __init__(self, titular, saldo):
        self.titular = titular
        self.saldo = saldo

    def consultar_saldo(self):
        print(f"\nTitular: {self.titular}")
        print(f"Saldo atual: {self.saldo:.2f} Kz")

    def depositar(self, valor):

        if valor > 0:
            self.saldo += valor
            print("✅ Depósito realizado.")
            print(f"✅ Depósito realizado.\nSaldo atual: {self.saldo:.2f} Kz")
            
        else:
            print("❌ Valor inválido.")

    def levantar(self, valor):

        if valor > 0 and valor <= self.saldo:
            self.saldo -= valor
            print("✅ Levantamento realizado.")
            print(f"✅ Levantamento realizado.\nSaldo atual: {self.saldo:.2f} Kz")

        else:
            print("❌ Saldo insuficiente ou valor inválido.")







def jogo():
	
	print("\n=====JOGO de ADVINHA=====")
	print("\n Escolha um número de 1 a 10.")
	
	N_secreto = r.randint(1, 10)
	
	while True:
		
		palpite = int(input("\nEscolha :"))
	
		if palpite == N_secreto:
			print("\nCerto!")
			
			print("\nDigite \'C\'ontinuar e \'S\'air.")
			
			escolha = input("\nResposta :").lower().strip()
			
			if escolha == 's':
				return menu()
				
			elif escolha == 'c':
				jogo()
				
			else:
				print(" Opção Inválida")
				
		
		elif palpite > N_secreto:
			print("=======Palpite======")
			print(f"O número é menor q {palpite}")
			print("===================")
			
		
		elif palpite < N_secreto:
				print("=======Palpite======")
				print(f"O número é maior q {palpite}")
				print("===================")


def calculadora():
    
    print("\n========== CALCULADORA ==========")

    try:

        a = float(input("1º Valor: "))
        b = float(input("2º Valor: "))

        print(f"\nSoma: {a+b}")
        print(f"Subtração: {a-b}")
        print(f"Multiplicação: {a*b}")

        try:
            print(f"Divisão: {a/b}")

        except ZeroDivisionError:
            print("Não existe divisão por zero.")

    except ValueError:
        print("Digite apenas números.")






def conversao():
	print("\n=====CONVERSÃO de Unidades=====")
	
	print("[Km -> m & m -> Km]]")
	
	unidade = int(input("\nValor :"))
	
	Km = (unidade * 1) / 1000
	M = (unidade * 1000) / 1
	
	
	print(f"\n{unidade} m = {Km} kilometro(s)")
	
	print(f"{unidade} km equivale a {M} metro(s)")
	
	




def menu():
	while True:
	   	
	    print("\n======================")
	    print("        MENU")
	    print("======================")
	    print("1 - IA Básica")
	    print("2 - Conta Bancária")
	    print("3 - Jogo de Adivinhação")
	    print("4 - Calculadora")
	    print("5 - Conversão de Unidades")
	    print("6 - Sair")
	    
	    opcao = input("\nEscolha uma opção: ")
	    
	    if opcao == "1":
	    	ia()
	    
	    elif opcao == "2":
	    	
	    	titular = input("Nome do titular: ")
	    	
	    	try:
	    		saldo = float(input("Saldo inicial: "))
	    		conta = ContaBancaria(titular, saldo)
	    		while True:
	    		    
	    			print("\n===== CONTA BANCÁRIA =====")
	    			print("1 - Consultar saldo")
	    			print("2 - Depositar")
	    			print("3 - Levantar")
	    			print("4 - Voltar ao menu")
	    			
	    			escolha = input("Opção: ")
	    			
	    			if escolha == "1":
	    				conta.consultar_saldo()
	    				
	    			elif escolha == "2":
	    				valor = float(input("Valor do depósito: "))
	    				
	    				conta.depositar(valor)
	    				
	    			elif escolha == "3":
	    			            	
	    			    valor = float(input("Valor do levantamento: "))
	    			    
	    			    conta.levantar(valor)
	    			
	    			elif escolha == "4":
	    				break
	    				
	    			else:
	    				print("Opção inválida.")
	    				
	    	except ValueError:
	    	      print("Saldo inválido.")
	    	      
	    elif opcao == "3":
	    	jogo()
	    	
	    elif opcao == "4":
	    	calculadora()
	    
	    elif opcao == "5":
	    	conversao()
	    
	    elif opcao == "6":
	       print("\nEncerrando o programa...")
	       break
	       
	   #else:
#	   	print("Opção Inválida")

print("=================")
print("     IP_OS v1.1")
print("=================")
menu()
