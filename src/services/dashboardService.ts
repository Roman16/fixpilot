import {baseService} from "@/services/baseService";
import {IDashboard} from "@/types/dashboard";

class dashboardService extends baseService {
    getDashboard() {
        return this.get<IDashboard>('/dashboard');
    }
}

export default new dashboardService();
