import simpy
import numpy as np
import csv
import matplotlib.pyplot as plt

# Параметры модели
SIMULATION_TIME = 2000  # Общее время симуляции в минутах
ARRIVAL_INTERVAL = (8.7, 10.3)  # Интервал прибытия (Uniform)
CASHIER_SERVICE_TIME = (2.3, 0.7)  # Среднее и отклонение для кассира (Normal)
SELLER_SERVICE_TIME = (10, 1.4)  # Среднее и отклонение для продавца (Normal)

class ShopSimulation:
    def __init__(self, env):
        self.env = env
        self.cashier = simpy.Resource(env, capacity=1)  # Кассир (1 ресурс)
        self.seller = simpy.Resource(env, capacity=1)    # Продавец (1 ресурс)
        
        # Статистика
        self.cashier_busy_time = 0
        self.seller_busy_time = 0
        self.cashier_queue_lengths = []
        self.seller_queue_lengths = []
        self.cashier_service_times = []
        self.seller_service_times = []
        
    def customer_process(self, customer_id):
        # Прибытие к кассиру
        arrival_time = self.env.now
        print(f"Покупатель {customer_id} прибыл в {arrival_time:.2f} мин.")
        
        # Ждём кассира
        with self.cashier.request() as req:
            yield req
            start_service = self.env.now
            self.cashier_queue_lengths.append(len(self.cashier.queue))  # Записываем длину очереди
            
            # Обслуживание у кассира
            service_time = max(0, np.random.normal(CASHIER_SERVICE_TIME[0], CASHIER_SERVICE_TIME[1]))
            yield self.env.timeout(service_time)
            self.cashier_service_times.append(service_time)
            self.cashier_busy_time += service_time
            print(f"Покупатель {customer_id} обслужен кассиром за {service_time:.2f} мин.")
        
        # Переход к продавцу
        with self.seller.request() as req:
            yield req
            start_service = self.env.now
            self.seller_queue_lengths.append(len(self.seller.queue))  # Записываем длину очереди
            
            # Обслуживание у продавца
            service_time = max(0, np.random.normal(SELLER_SERVICE_TIME[0], SELLER_SERVICE_TIME[1]))
            yield self.env.timeout(service_time)
            self.seller_service_times.append(service_time)
            self.seller_busy_time += service_time
            print(f"Покупатель {customer_id} обслужен продавцом за {service_time:.2f} мин.")
        
        print(f"Покупатель {customer_id} завершил покупку в {self.env.now:.2f} мин.")
    
    def customer_generator(self):
        customer_id = 0
        while True:
            # Генерируем интервал прибытия
            arrival_interval = np.random.uniform(ARRIVAL_INTERVAL[0], ARRIVAL_INTERVAL[1])
            yield self.env.timeout(arrival_interval)
            
            # Запускаем процесс для нового покупателя
            self.env.process(self.customer_process(customer_id))
            customer_id += 1

def export_statistics_to_csv(shop, simulation_time):
    # Основная статистика (с проверками на пустые списки)
    cashier_utilization = shop.cashier_busy_time / simulation_time if simulation_time > 0 else 0
    seller_utilization = shop.seller_busy_time / simulation_time if simulation_time > 0 else 0
    
    cashier_avg_queue = np.mean(shop.cashier_queue_lengths) if shop.cashier_queue_lengths else 0
    cashier_max_queue = max(shop.cashier_queue_lengths) if shop.cashier_queue_lengths else 0
    seller_avg_queue = np.mean(shop.seller_queue_lengths) if shop.seller_queue_lengths else 0
    seller_max_queue = max(shop.seller_queue_lengths) if shop.seller_queue_lengths else 0
    
    cashier_avg_service = np.mean(shop.cashier_service_times) if shop.cashier_service_times else 0
    seller_avg_service = np.mean(shop.seller_service_times) if shop.seller_service_times else 0
    
    # Экспорт в CSV
    with open('simulation_results.csv', 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Метрика', 'Значение'])
        writer.writerow(['Загрузка кассира (%)', f"{cashier_utilization:.2%}"])
        writer.writerow(['Загрузка продавца (%)', f"{seller_utilization:.2%}"])
        writer.writerow(['Средняя очередь кассира', f"{cashier_avg_queue:.2f}"])
        writer.writerow(['Максимальная очередь кассира', cashier_max_queue])
        writer.writerow(['Средняя очередь продавца', f"{seller_avg_queue:.2f}"])
        writer.writerow(['Максимальная очередь продавца', seller_max_queue])
        writer.writerow(['Среднее время обслуживания кассира (мин)', f"{cashier_avg_service:.2f}"])
        writer.writerow(['Среднее время обслуживания продавца (мин)', f"{seller_avg_service:.2f}"])
    
    # Экспорт детальных данных очередей (опционально)
    with open('queue_details.csv', 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Кассир_очередь', 'Продавец_очередь'])
        for c, s in zip(shop.cashier_queue_lengths, shop.seller_queue_lengths):
            writer.writerow([c, s])
    
    print("Статистика экспортирована в simulation_results.csv и queue_details.csv")

def visualize_results(shop, simulation_time):
    # Вычисляем данные
    cashier_utilization = shop.cashier_busy_time / simulation_time if simulation_time > 0 else 0
    seller_utilization = shop.seller_busy_time / simulation_time if simulation_time > 0 else 0
    
    # График 1: Гистограмма длин очередей
    plt.figure(figsize=(12, 5))
    
    plt.subplot(1, 3, 1)
    if shop.cashier_queue_lengths:
        max_c = max(shop.cashier_queue_lengths)
        plt.hist(shop.cashier_queue_lengths, bins=range(0, max_c + 2), alpha=0.7, color='blue', edgecolor='black')
    plt.title('Распределение длин очередей у кассира')
    plt.xlabel('Длина очереди')
    plt.ylabel('Частота')
    
    plt.subplot(1, 3, 2)
    if shop.seller_queue_lengths:
        max_s = max(shop.seller_queue_lengths)
        plt.hist(shop.seller_queue_lengths, bins=range(0, max_s + 2), alpha=0.7, color='green', edgecolor='black')
    plt.title('Распределение длин очередей у продавца')
    plt.xlabel('Длина очереди')
    plt.ylabel('Частота')
    
    # График 2: Загрузка серверов
    plt.subplot(1, 3, 3)
    servers = ['Кассир', 'Продавец']
    utilizations = [cashier_utilization, seller_utilization]
    plt.bar(servers, utilizations, color=['blue', 'green'])
    plt.title('Загрузка серверов')
    plt.ylabel('Загрузка (%)')
    plt.ylim(0, 1)
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    plt.savefig('simulation_plots.png')  # Сохраняем графики в файл
    print("Графики сохранены в simulation_plots.png")

def run_simulation():
    env = simpy.Environment()
    shop = ShopSimulation(env)
    
    # Запускаем генератор покупателей
    env.process(shop.customer_generator())
    
    # Запускаем симуляцию
    env.run(until=SIMULATION_TIME)
    
    # Экспорт статистики
    export_statistics_to_csv(shop, SIMULATION_TIME)
    
    # Визуализация
    visualize_results(shop, SIMULATION_TIME)
    
    # Вывод в консоль (как раньше) — исправлено: используем SIMULATION_TIME
    cashier_utilization = shop.cashier_busy_time / SIMULATION_TIME if SIMULATION_TIME > 0 else 0
    seller_utilization = shop.seller_busy_time / SIMULATION_TIME if SIMULATION_TIME > 0 else 0  # Исправлено!
    
    cashier_avg_queue = np.mean(shop.cashier_queue_lengths) if shop.cashier_queue_lengths else 0
    cashier_max_queue = max(shop.cashier_queue_lengths) if shop.cashier_queue_lengths else 0
    seller_avg_queue = np.mean(shop.seller_queue_lengths) if shop.seller_queue_lengths else 0
    seller_max_queue = max(shop.seller_queue_lengths) if shop.seller_queue_lengths else 0
    
    cashier_avg_service = np.mean(shop.cashier_service_times) if shop.cashier_service_times else 0
    seller_avg_service = np.mean(shop.seller_service_times) if shop.seller_service_times else 0
    
    print("\n--- Результаты симуляции ---")
    print(f"Загрузка кассира: {cashier_utilization:.2%}")
    print(f"Загрузка продавца: {seller_utilization:.2%}")
    print(f"Средняя очередь у кассира: {cashier_avg_queue:.2f}")
    print(f"Максимальная очередь у кассира: {cashier_max_queue}")
    print(f"Средняя очередь у продавца: {seller_avg_queue:.2f}")
    print(f"Максимальная очередь у продавца: {seller_max_queue}")
    print(f"Среднее время обслуживания у кассира: {cashier_avg_service:.2f} мин")
    print(f"Среднее время обслуживания у продавца: {seller_avg_service:.2f} мин")

if __name__ == "__main__":
    run_simulation()
