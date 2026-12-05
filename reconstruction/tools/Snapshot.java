/** Prints the animation state of the kernel at a model time (used by tools/render_layout_preview.py). */
public class Snapshot {
    public static void main(String[] a) {
        BinPickingCore.SimConfig c = new BinPickingCore.SimConfig();
        c.seed = 2026; c.strategy = BinPickingCore.SelectionStrategy.fromPaperNumber(Integer.parseInt(a[1]));
        BinPickingCore.PickingEngine e = BinPickingCore.PickingEngine.create(c);
        double t = Double.parseDouble(a[0]);
        e.processEventsUntil(t);
        java.util.List<BinPickingCore.SKUTote> v = new java.util.ArrayList<>(e.inbound); v.addAll(e.returning);
        for (BinPickingCore.SKUTote x : v) { double[] p = BinPickingCore.StationLayout.totePosition(e, x, t);
            System.out.println("TOTE " + p[0] + " " + p[1] + " " + e.items[x.itemIndex].skuId + " " + x.state); }
        for (BinPickingCore.OrderTote s : e.slots) { double[] p = BinPickingCore.StationLayout.orderTotePosition(e, s, t);
            System.out.println("ORDER " + p[0] + " " + p[1] + " " + (s.order == null ? "-" : ("#" + s.order.orderId + "_" + s.order.picked + "/" + s.order.itemIndex.length)) + " " + s.state); }
        double[] tool = BinPickingCore.StationLayout.robotTool(e, t);
        double[] el = BinPickingCore.StationLayout.elbow(380, 430, tool[0], tool[1], 100, 100);
        System.out.println("ROBOT " + tool[0] + " " + tool[1] + " " + el[0] + " " + el[1] + " " + e.robot.state.name() + " " + e.tes.mounted);
    }
}
