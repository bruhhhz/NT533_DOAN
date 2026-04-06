# Báo Cáo Tiến Độ Giữa Kỳ & Hướng Dẫn Kỹ Thuật Đánh Giá Lần Lượt 3 Môi Trường
**Môn học:** Hệ Tính Toán Phân Bố Đám Mây  
**Tên đề tài:** Cost and Performance Comparison of Virtual Machines, Containers, and Serverless Computing using Docker and OpenFaaS
**Đồ án NT533.Q21 - Dành cho Triển khai & Testing Thực Tế**

---

## Phần 1. Mức độ hoàn thành công việc
Tiến độ đồ án tính đến thời điểm hiện tại đạt **90%** tổng khối lượng yêu cầu. Cụ thể:

- [x] **Giai đoạn 1**: Phân tích, thiết kế kiến trúc hệ thống và xây dựng Ứng dụng Benchmark chuyên dụng (Hoàn thành 100%).
- [x] **Giai đoạn 2**: Đóng gói và thiết lập hạ tầng IaC cho 3 môi trường (Hoàn thành 100%).
  - Môi trường VM thông qua Vagrant/VirtualBox.
  - Môi trường Container thông qua Docker Compose.
  - Môi trường Serverless thông qua Kubernetes (k3d) & OpenFaaS.
- [x] **Giai đoạn 3**: Viết script thu thập số liệu tự động bằng công cụ `wrk` và thiết kế Dashboard trực quan dựa trên biểu đồ ChartJS (Hoàn thành 100%).
- [ ] **Giai đoạn 4**: Thực hiện chạy mô phỏng tải trên toàn bộ môi trường phần cứng thực tế và viết báo cáo phân tích cuối kỳ (Đang tiến hành, hoàn thành 50%).

---

## Phần 2. Hướng Dẫn Kỹ Thuật Đánh Giá (Testing)

> **Quy tắc cốt lõi:** Chỉ khởi chạy **MỘT** môi trường tại một thời điểm để máy tính không bị quá tải bộ nhớ và các môi trường không bị tranh chấp cổng mạng (Port `9000` / `5432`). Khi test xong môi trường này, bắt buộc phải tắt nó đi hoàn toàn thì mới được bật môi trường khác lên.

### 🟢 1. Môi Trường Container (Docker)
Đây là môi trường dễ chạy và mượt nhất nhờ Engine của Docker Desktop.

* **Bật môi trường:**
  1. Đảm bảo Docker Desktop đang bật.
  2. Mở Terminal / PowerShell và chạy:
     ```bash
     cd docker-deployment
     docker compose up -d --build
     ```
  3. Đợi khoảng 10-15 giây để Database PostgreSQL khởi động xong.
  4. Mở trình duyệt Web tại địa chỉ: [http://localhost:9000](http://localhost:9000).
* **Thực hiện Test (Mô phỏng):** Trong WSL2 (Linux) hoặc dùng Git Bash, bạn chạy công cụ `wrk` mô phỏng 100 người dùng:
  ```bash
  wrk -t4 -c100 -d15s --latency http://localhost:9000/benchmark/mixed
  ```
* **Tắt môi trường:**
  ```bash
  docker compose down
  ```

---

### 🟡 2. Môi Trường Virtual Machine (Vagrant & VirtualBox)
Môi trường này mô phỏng máy ảo Ubuntu nặng nề đầy đủ nhất với hệ thống quản lý Process `systemd`.

* **Bật môi trường:**
  1. Cần cài sẵn: VirtualBox và HashiCorp Vagrant.
  2. Mở Terminal với quyền **Administrator** (tránh lỗi Network cấp phát) và chạy:
     ```bash
     cd vm-deployment
     vagrant up
     ```
     *(Quá trình này tùy theo mạng sẽ mất từ 3-8 phút để cài Ubuntu và apt-get update)*
  3. Ứng dụng sau khi cài cũng được Vagrant ánh xạ ra Port 9000 ở Local.
  4. Truy cập web: [http://localhost:9000](http://localhost:9000)
* **Thực hiện Test (Mô phỏng):** Chạy tương tự như ở môi trường Docker. Tại WSL2/Linux:
  ```bash
  wrk -t4 -c100 -d15s --latency http://localhost:9000/benchmark/mixed
  ```
* **Tắt môi trường (Tuyệt đối không tắt ngang VirtualBox):**
  ```bash
  vagrant halt
  ```
  *(Nếu muốn xóa hoàn toàn máy ảo tiết kiệm bộ nhớ máy tính: `vagrant destroy -f`)*

---

### 🟣 3. Môi Trường Serverless (OpenFaaS trên k3d)
Môi trường này phức tạp nhất, được chạy hoàn toàn trên nền tảng của Kubernetes ảo (K3D). Bắt buộc phải cấu hình trong môi trường **Linux/WSL2**.

* **Bật môi trường:**
  1. Mở Ubuntu/WSL2 trên Windows của bạn.
  2. Cấp quyền thực thi và chạy tệp cấu hình đồ án:
     ```bash
     cd serverless-deployment
     chmod +x openfaas-setup.sh
     ./openfaas-setup.sh
     ```
  3. Script sẽ tự động cấu hình ra **Port 8080**.
* **Thực hiện Test (Mô phỏng):** Điểm khác biệt của Serverless là OpenFaaS có HTTP Endpoint khác (gọi vào function tên là `tri-stack-function`). Bên phía WSL chạy lệnh:
  ```bash
  wrk -t4 -c100 -d15s --latency http://localhost:8080/function/tri-stack-function/benchmark/mixed
  ```
  *(Lưu ý quá trình theo dõi độ trễ ở Serverless sẽ xuất hiện hiệu ứng Cold-Start)*
* **Tắt môi trường:** Xóa cụm cấu hình tạm trong K3D:
  ```bash
  k3d cluster delete openfaas
  ```

---

## Phần 3. Bước Cuối: Gộp Kết Quả (Parse Results) đồ thị ChartJS
Thay vì tự test bằng lệnh gõ tay bên trên thì bạn có thể dùng đoạn Script tự động chạy liên tục từ mốc N=10 cho đến N=200 users và tự xuất JSON đồ thị.

1. Bật 1 trong 3 môi trường.
2. Sang Shell WSL2 chạy lệnh tương ứng:
   ```bash
   cd load-testing
   ./run_all_tests.sh docker       # Hoặc vm, hoặc serverless
   ```
3. Sau khi file báo cáo sinh ra ở thư mục `results/raw`, tiếp tục chạy lệnh biên dịch tệp cho biểu đồ Web:
   ```bash
   python3 parse_results.py
   ```
4. Cuối cùng, mở giao diện tệp HTML `dashboard/index.html` trong trình duyệt bất kỳ để lấy biểu đồ so sánh xuất ra đưa vào Slide / Word đồ án một cách dễ dàng.
