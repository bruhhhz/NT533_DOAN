# Đồ án Hệ tính toán phân bố - NT533.Q21

**Tên đề tài:** Cost and Performance Comparison of Virtual Machines, Containers, and Serverless Computing using Docker and OpenFaaS
<br>
**Sinh viên thực hiện:** 
<br>
| STT | Họ và tên            | MSSV     |
|-----|----------------------|----------|
| 1   |   Đỗ Trần Tuấn Kiệt  | 23520811 |
| 2   |   Huỳnh Minh Hiếu    | 23520477 |
| 3   |   Phùng Gia Kiệt     | 23520818 |
| 4   |   Nguyễn Phát Đạt    | 23520258 |

---

## 📖 1. Giới thiệu đề tài

Đề tài này nhằm mục đích đánh giá và so sánh chi phí, hiệu năng của ba mô hình triển khai phổ biến nhất hiện nay trong hệ thống điện toán đám mây và hệ phân tán, bao gồm:
- **Virtual Machine (VM)**: Máy ảo truyền thống sử dụng Vagrant và VirtualBox.
- **Container**: Kiến trúc ứng dụng đóng gói sử dụng Docker.
- **Serverless**: Kiến trúc không máy chủ (FaaS) ứng dụng nền tảng OpenFaaS.

Thay vì so sánh lý thuyết, nhóm đi sâu vào thực hành thông qua việc **xây dựng một thống Benchmarking chung** nhằm mô phỏng các Profile Tải tiêu chuẩn (CPU-bound, I/O-bound, và Mixed-bound), sau đó triển khai ứng dụng này lên độc lập 3 môi trường trên, để tiến hành mô phỏng tải độ tin cậy cao và thu thập số liệu chi tiết.

## 🎯 2. Mục tiêu nghiên cứu

1. **Về Hiệu năng (Performance)**:
   - Đo lường độ trễ (Latency: Avg, p50, p99).
   - Đo lường thông lượng (Throughput / Requests per Second - RPS).
   - Đánh giá khả năng chịu tải cao với mức người dùng đồng thời tăng dần (Auto-scaling & Degradation).
2. **Về Tài nguyên (Resources)**:
   - Thời gian khởi động dịch vụ (Cold Start Time / Startup Time).
   - Mức tiêu thụ tài nguyên phần cứng % CPU và RAM (khi hệ thống Idle vs khi chịu tải).
3. **Về Chi phí (Cost)**:
   - Phân tích chi phí cấp phát liên tục (VM/Docker) vs Chi phí tính toán theo request (Serverless).

## 🏛 3. Kiến trúc Ứng dụng & Triển khai

### Ứng dụng Benchmark (BenchTask)
Được phát triển bằng **Python Flask** và cơ sở dữ liệu **PostgreSQL**, cung cấp giao diện Web và các RESTful APIs tương tự như cấu trúc của một ứng dụng thực tiễn điển hình. Ứng dụng tích hợp sẵn 3 endpoint đo tải chính:
- `/benchmark/cpu`: Tính toán số nguyên tố nặng rẽ nhánh.
- `/benchmark/io`: Truy vấn I/O Read/Write liên tục xuống Database.
- `/benchmark/mixed`: Hỗn hợp hai chức năng trên kèm mã hóa SHA-256.

### Mô hình 3 Môi trường
- **Môi trường 1 (VM)**: Cấu hình tự động cơ sở hạ tầng (IaC) thông qua tệp `Vagrantfile` + Bash script, thiết lập Ubuntu 22.04 LTS native process.
- **Môi trường 2 (Docker)**: Triển khai Multi-container với cơ sở dữ liệu PostgreSQL Container, Flask Application Container và một NGINX Reverse Proxy Container phân tải.
- **Môi trường 3 (Serverless)**: Khởi tạo cụm Kubernetes nội bộ chuyên dụng nhẹ thông qua `k3d`, sau đó triển khai core Services thông qua `OpenFaaS`. Hàm (Function) được auto-scale tự động từ 1 lên đến 10 Replica tùy theo mức độ tải.

---

## 🛠 4. Hướng dẫn sử dụng & Chạy ứng dụng

Kho lưu trữ đã được phân chia theo thư mục một cách có cấu trúc:

```
├── benchmark-app/              ← Mã nguồn chính của ứng dụng
├── docker-deployment/          ← Cấu hình triển khai Container
├── serverless-deployment/      ← Cấu hình triển khai OpenFaaS
├── vm-deployment/              ← Cấu hình triển khai Machine
├── load-testing/               ← Công cụ mô phỏng tải (wrk)
└── dashboard/                  ← Báo cáo kết quả trực quan
```

### Triển khai Môi trường:
> **Lưu ý**: Khuyến khích kiểm tra nhanh với **Docker** trước khi chạy VM (tốn dung lượng tải).

* **Chạy với Docker**: 
  ```bash
  cd docker-deployment && docker compose up -d --build
  ```
  Truy cập ứng dụng: `http://localhost:9000`

* **Chạy với VM**: Cần có VirtualBox và Vagrant.
  ```bash
  cd vm-deployment && vagrant up
  ```

* **Chạy với Serverless (WSL2/Linux)**: Cần Docker backend chạy.
  ```bash
  cd serverless-deployment && ./openfaas-setup.sh
  ```

### Mô phỏng tải tự động:
Mô hình mô phỏng tự động cho phép chạy stress-testing cả 3 ứng dụng liên tiếp dưới các mốc đồng thời (Concurrencies: 10, 50, 100, 200). Đảm bảo Linux có cài `wrk` (`sudo apt install wrk`).
```bash
cd load-testing
./run_all_tests.sh all
python3 parse_results.py
```

### Xem kết quả cuối cùng:
Sau khi Parse Results, mở trình duyệt tệp tin: `dashboard/index.html` để đánh giá kết quả theo thời gian thực dưới dạng biểu đồ ChartJS phân tích các hệ quy chiếu (Latency, CPU/RAM Footprint, Scale Response).

---

