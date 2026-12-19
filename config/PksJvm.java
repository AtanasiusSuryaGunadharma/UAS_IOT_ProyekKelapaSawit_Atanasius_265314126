import java.util.Arrays;
import java.lang.reflect.InvocationTargetException;

/** Menutup JVM milik proyek melalui shutdown hooks saat stdin induk ditutup. */
class PksJvm {
    public static void main(String[] args) throws Throwable {
        Thread watcher = new Thread(() -> {
            try {
                while (System.in.read() >= 0) { }
            } catch (java.io.IOException done) { }
            System.exit(0);
        }, "pks-parent");
        watcher.setDaemon(true);
        watcher.start();
        try {
            Class.forName(args[0]).getMethod("main", String[].class)
                 .invoke(null, (Object) Arrays.copyOfRange(args, 1, args.length));
        } catch (InvocationTargetException e) {
            throw e.getCause();
        }
    }
}
