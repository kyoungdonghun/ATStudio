import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;

public final class FixtureIdentity {
    @SuppressWarnings("removal")
    public static void main(String[] args) throws Exception {
        if (args.length != 0 || System.getSecurityManager() == null
                || !System.getSecurityManager().getClass().getName().equals("FixtureSockets")) {
            throw new IllegalStateException();
        }
        Path work = Path.of("/work");
        int uid = (int) Files.getAttribute(work, "unix:uid", LinkOption.NOFOLLOW_LINKS);
        if (uid < 61184 || uid > 65519) throw new IllegalStateException();
        String owner = Files.getOwner(work, LinkOption.NOFOLLOW_LINKS).getName();
        if (owner.equals(System.getProperty("user.name"))) {
            System.out.println("MATCH");
        } else if (owner.equals(Integer.toString(uid))) {
            System.out.println("NUMERIC_MISMATCH");
        } else {
            System.out.println("OTHER_MISMATCH");
        }
    }
}
