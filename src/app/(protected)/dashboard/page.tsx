import {Heading} from "@/app/components/layout/Heading/Heading";
import {Dashboard} from "@/app/components/Dashbord/Dashboard";

export default function DashboardPage() {
    return (<div className="dashboard-page">
        <Heading title={'Статистика'}/>

        <Dashboard/>
    </div>)
}
