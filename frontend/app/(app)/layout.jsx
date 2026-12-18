import AppNav from "@/components/AppNav";
import Footer from "@/components/Footer";

export default function AppLayout({ children }) {
  return (<><AppNav />{children}<Footer /></>);
}
